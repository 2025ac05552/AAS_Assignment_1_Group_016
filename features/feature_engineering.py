
import json
import duckdb
import pandas as pd

from pathlib import Path
from datetime import date, datetime, timedelta
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.project_io import load_settings


# -------------------------------------------------
# PROJECT CONFIGURATION
# -------------------------------------------------

DATABASE_PATH = (

    PROJECT_ROOT
    / "data"
    / "warehouse"
    / "aas_warehouse.duckdb"
)

AS_OF_DATE = date.fromisoformat(load_settings()["as_of_date"])



def main():
    # -------------------------------------------------
    # CONNECT TO DUCKDB
    # -------------------------------------------------

    connection = duckdb.connect(str(DATABASE_PATH))

    print("\nFEATURE ENGINEERING")
    print("-" * 60)


    # -------------------------------------------------
    # LOAD WAREHOUSE TABLES
    # -------------------------------------------------

    def load_table(table_name):
        return connection.execute(
            f'SELECT * FROM "{table_name}"'
        ).fetchdf().to_dict("records")


    employees = load_table("employee_role_employees")
    cases = load_table("employee_role_journey_cases")
    resumes = load_table("employee_role_resumes")
    job_descriptions = load_table("employee_role_job_descriptions")
    competency_matrices = load_table("employee_role_competency_matrices")
    interview_feedback = load_table("employee_role_interview_feedback")
    expectations = load_table("employee_role_unsaid_expectations")
    appraisals = load_table("employee_role_appraisals")
    feedback_360 = load_table("employee_role_feedback_360")

    work_stack = load_table("projects_work_stack_requirements")
    poc_briefs = load_table("projects_poc_briefs")
    project_delivery = load_table("projects_project_delivery")

    schedules = load_table("workforce_employee_schedules")
    leave_records = load_table("workforce_leave_records")
    workload_events = load_table("workforce_workload_events")


    # -------------------------------------------------
    # HELPER FUNCTIONS
    # -------------------------------------------------

    def find_record(records, field, value):
        for record in records:
            if record.get(field) == value:
                return record
        return None


    def normalize_list(values):

        if values is None:
            return set()

        return {
            str(value).strip().lower()
            for value in values
        }

    def parse_date(value):
        if not value:
            return None
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()


    def average_rating(record):
        rating_fields = [
            "technical_rating",
            "delivery_rating",
            "collaboration_rating",
            "leadership_rating"
        ]

        ratings = [
            record[field]
            for field in rating_fields
            if record.get(field) is not None
        ]

        return round(sum(ratings) / len(ratings), 2) if ratings else None


    # -------------------------------------------------
    # FEATURE CALCULATION
    # -------------------------------------------------

    feature_records = []

    for case in cases:

        employee_id = case["employee_id"]
        case_id = case["case_id"]
        journey = case["journey_type"]

        employee = find_record(
            employees, "employee_id", employee_id
        )

        matrix = find_record(
            competency_matrices, "employee_id", employee_id
        )

        resume = find_record(
            resumes, "employee_id", employee_id
        )

        jd = find_record(
            job_descriptions,
            "jd_id",
            case.get("target_jd_id")
        )

        feature = {
            "employee_id": employee_id,
            "case_id": case_id,
            "journey_type": journey,
            "as_of_date": AS_OF_DATE.isoformat()
        }

        # ---------------------------------------------
        # 1. RESUME TO ROLE FIT
        # ---------------------------------------------

        if journey == "onboarding" and resume and jd:

            resume_skills = normalize_list(resume.get("skills"))
            required_skills = normalize_list(jd.get("required_skills"))

            matched = resume_skills.intersection(required_skills)

            feature["resume_role_fit_pct"] = (
                round(len(matched) / len(required_skills) * 100, 2)
                if required_skills else None
            )

            feature["resume_matched_skills"] = json.dumps(sorted(matched))
            feature["resume_missing_skills"] = json.dumps(
                sorted(required_skills - resume_skills)
            )

        else:
            feature["resume_role_fit_pct"] = None
            feature["resume_matched_skills"] = "[]"
            feature["resume_missing_skills"] = "[]"

        # ---------------------------------------------
        # 2. ONBOARDING COMPETENCY GAP
        # ---------------------------------------------

        onboarding_gaps = []

        if journey == "onboarding" and matrix:

            for skill, levels in matrix.get("competencies", {}).items():

                if levels["current_level"] < levels["required_level"]:
                    onboarding_gaps.append(skill)

        feature["onboarding_competency_gaps"] = json.dumps(
            sorted(onboarding_gaps)
        )

        # ---------------------------------------------
        # 3. INTERVIEW FEEDBACK
        # ---------------------------------------------

        employee_interviews = [
            item for item in interview_feedback
            if item.get("employee_id") == employee_id
        ]

        feature["interview_feedback_status"] = (
            "available" if employee_interviews
            else "no_records_available"
        )

        # ---------------------------------------------
        # 4. RESPONSIBILITY DELTA
        # ---------------------------------------------

        employee_expectations = find_record(
            expectations, "employee_id", employee_id
        )

        responsibilities = normalize_list(
            jd.get("responsibilities", []) if jd else []
        )

        additional_expectations = []

        if journey == "onboarding" and employee_expectations:

            additional_expectations = [
                item for item in employee_expectations.get("expectations", [])
                if item.strip().lower() not in responsibilities
            ]

        review_status = (
            employee_expectations.get("review_status")
            if employee_expectations else "no_records"
        )
        approved_statuses = {"approved", "confirmed", "manager_confirmed", "approved_by_manager"}
        feature["responsibility_proposed_delta_count"] = len(additional_expectations)
        feature["responsibility_delta_count"] = (
            len(additional_expectations)
            if str(review_status).strip().lower() in approved_statuses else 0
        )
        feature["responsibility_review_status"] = review_status

        # ---------------------------------------------
        # 5. PROMOTION READINESS GAP
        # ---------------------------------------------

        promotion_gaps = []
        promotion_not_assessed = []

        if journey == "promotion" and matrix and jd:

            competencies = matrix.get("competencies", {})

            for skill in jd.get("required_skills", []):

                levels = competencies.get(skill)

                if levels is None:
                    promotion_not_assessed.append(skill)

                elif levels["current_level"] < levels["required_level"]:
                    promotion_gaps.append(skill)

        feature["promotion_competency_gaps"] = json.dumps(
            sorted(promotion_gaps)
        )

        feature["promotion_not_assessed"] = json.dumps(
            sorted(promotion_not_assessed)
        )

        # ---------------------------------------------
        # 6. APPRAISAL PERFORMANCE
        # ---------------------------------------------

        employee_appraisals = [
            item for item in appraisals
            if item.get("employee_id") == employee_id
        ]

        ratings = [
            average_rating(item)
            for item in employee_appraisals
        ]

        ratings = [value for value in ratings if value is not None]

        feature["appraisal_average_rating"] = (
            round(sum(ratings) / len(ratings), 2)
            if ratings else None
        )

        feature["appraisal_review_count"] = len(employee_appraisals)

        feature["appraisal_trend_status"] = (
            "multiple_periods_available"
            if len(employee_appraisals) > 1
            else "trend_unavailable"
        )

        # ---------------------------------------------
        # 7. 360 DEGREE FEEDBACK
        # ---------------------------------------------

        employee_feedback = [
            item for item in feedback_360
            if item.get("employee_id") == employee_id
        ]

        feedback_ratings = [
            item["rating"]
            for item in employee_feedback
            if item.get("rating") is not None
        ]

        strengths = []
        development_areas = []

        for item in employee_feedback:
            strengths.extend(item.get("strengths", []))
            development_areas.extend(
                item.get("development_feedback", [])
            )

        feature["feedback_360_average_rating"] = (
            round(sum(feedback_ratings) / len(feedback_ratings), 2)
            if feedback_ratings else None
        )

        feature["feedback_360_strengths"] = json.dumps(strengths)
        feature["feedback_360_development_areas"] = json.dumps(
            development_areas
        )

        # ---------------------------------------------
        # 8. WORK-STACK SKILL GAP
        # ---------------------------------------------

        requirement = find_record(
            work_stack, "employee_id", employee_id
        )

        missing_stack_skills = []

        if journey == "work_stack" and requirement:

            current_stack = normalize_list(
                requirement.get("current_stack")
            )

            required_skills = normalize_list(
                requirement.get("required_skills")
            )

            missing_stack_skills = sorted(
                required_skills - current_stack
            )

        feature["work_stack_missing_skills"] = json.dumps(
            missing_stack_skills
        )

        # ---------------------------------------------
        # 9. POC DELIVERY URGENCY
        # ---------------------------------------------

        required_by = None
        priority = None
        poc_deadline = None

        if requirement:
            required_by = parse_date(requirement.get("required_by"))
            priority = requirement.get("priority")

        poc = find_record(
            poc_briefs, "employee_id", employee_id
        )

        if poc:
            poc_deadline = parse_date(poc.get("deadline"))

        days_until_required = (
            (required_by - AS_OF_DATE).days
            if required_by else None
        )

        delivery = find_record(
            project_delivery, "employee_id", employee_id
        )
        milestone_date = parse_date(
            delivery.get("target_milestone_date") if delivery else None
        )
        days_until_milestone = (
            (milestone_date - AS_OF_DATE).days if milestone_date else None
        )
        priority_weights = {"low": 1, "medium": 2, "high": 3, "critical": 4}
        priority_weight = priority_weights.get(str(priority).strip().lower(), 1) if priority else None
        deadline_candidates = [x for x in [days_until_required, days_until_milestone, (poc_deadline - AS_OF_DATE).days if poc_deadline else None] if x is not None]
        nearest_deadline = min(deadline_candidates) if deadline_candidates else None
        if nearest_deadline is None:
            deadline_weight = None
        elif nearest_deadline < 0:
            deadline_weight = 5
        elif nearest_deadline <= 7:
            deadline_weight = 4
        elif nearest_deadline <= 14:
            deadline_weight = 3
        elif nearest_deadline <= 30:
            deadline_weight = 2
        else:
            deadline_weight = 1
        feature["work_stack_priority"] = priority
        feature["days_until_required_by"] = days_until_required
        feature["poc_deadline"] = (
            poc_deadline.isoformat() if poc_deadline else None
        )
        feature["project_delivery_status"] = delivery.get("delivery_status") if delivery else None
        feature["days_until_delivery_milestone"] = days_until_milestone
        feature["poc_urgency_priority_weight"] = priority_weight
        feature["poc_urgency_deadline_weight"] = deadline_weight
        feature["poc_delivery_urgency_score"] = (
            priority_weight * deadline_weight
            if priority_weight is not None and deadline_weight is not None else None
        )

        # ---------------------------------------------
        # 10. WEEKLY AVAILABLE LEARNING HOURS
        # ---------------------------------------------

        schedule = find_record(
            schedules, "employee_id", employee_id
        )

        base_learning_hours = 0.0
        leave_reduction = 0.0
        workload_adjustment = 0.0
        working_days = []
        hours_per_day = 0.0

        if schedule:

            base_learning_hours = float(
                schedule.get("available_learning_hours_per_week", 0)
            )

            working_days = schedule.get("working_days", [])
            hours_per_day = float(
                schedule.get("working_hours_per_day", 8)
            )

            period_end = AS_OF_DATE + timedelta(days=6)

            for leave in leave_records:

                if (
                    leave.get("employee_id") == employee_id
                    and leave.get("approval_status") == "approved"
                ):

                    start = parse_date(leave.get("start_date"))
                    end = parse_date(leave.get("end_date"))

                    if start and end:

                        current_day = max(start, AS_OF_DATE)
                        final_day = min(end, period_end)

                        while current_day <= final_day:

                            if current_day.strftime("%A") in working_days:
                                leave_reduction += (
                                    base_learning_hours / len(working_days)
                                    if working_days else 0
                                )

                            current_day += timedelta(days=1)

            # -----------------------------------------
            # 11. WEEKLY WORKLOAD
            # -----------------------------------------

            for event in workload_events:

                if event.get("employee_id") == employee_id:

                    start = parse_date(event.get("start_date"))
                    end = parse_date(event.get("end_date"))

                    if (
                        start and end
                        and start <= period_end
                        and end >= AS_OF_DATE
                    ):

                        workload_adjustment += float(
                            event.get("learning_capacity_change_hours", 0)
                        )

        available_hours = max(
            0,
            base_learning_hours
            - leave_reduction
            + workload_adjustment
        )

        feature["weekly_available_hours"] = round(
            available_hours, 2
        )

        feature["scheduled_working_hours"] = round(
            hours_per_day * len(working_days)
            if schedule else 0, 2
        )

        feature["workload_capacity_adjustment_hours"] = round(
            workload_adjustment, 2
        )

        feature_records.append(feature)


    # -------------------------------------------------
    # SAVE FEATURES TO DUCKDB
    # -------------------------------------------------

    feature_dataframe = pd.DataFrame(feature_records)

    connection.register(
        "feature_dataframe",
        feature_dataframe
    )

    connection.execute("""
        CREATE OR REPLACE TABLE offline_employee_features AS
        SELECT * FROM feature_dataframe
    """)

    connection.unregister("feature_dataframe")


    # -------------------------------------------------
    # VERIFICATION
    # -------------------------------------------------

    print("\nFEATURE ENGINEERING SUMMARY")
    print("-" * 60)

    print("Employee journey records:", len(feature_records))
    print("Feature columns:", len(feature_dataframe.columns))

    print("\nRECORDS BY JOURNEY")

    print(
        feature_dataframe.groupby("journey_type")
        .size()
        .to_string()
    )

    print("\nFEATURE STORE VERIFICATION")

    result = connection.execute("""
        SELECT
            employee_id,
            journey_type,
            resume_role_fit_pct,
            appraisal_average_rating,
            weekly_available_hours
        FROM offline_employee_features
        ORDER BY employee_id
    """).fetchdf()

    print(result.to_string(index=False))

    print("\nFEATURE TABLE CREATED: offline_employee_features")

    connection.close()

    print("\nFEATURE ENGINEERING: SUCCESS")

if __name__ == "__main__":
    main()

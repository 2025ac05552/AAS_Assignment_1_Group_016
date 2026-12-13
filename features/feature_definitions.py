
# Feature definitions for AAS Assignment I

FEATURE_DEFINITIONS = {

    # -------------------------------------------------
    # ONBOARDING FEATURES
    # -------------------------------------------------

    "resume_role_fit": {
        "description": "Measures how well an employee's experience and skills match the assigned role.",
        "journey": "onboarding",
        "source": ["resumes", "job_descriptions"],
        "category": "role_fit",
        "leakage_risk": "low"
    },

    "onboarding_competency_gap": {
        "description": "Identifies competencies where the employee's current level is below the required level.",
        "journey": "onboarding",
        "source": ["competency_matrices", "job_descriptions"],
        "category": "competency",
        "leakage_risk": "low"
    },

    "interview_strengths_gaps": {
        "description": "Summarises strengths and improvement areas from interview feedback.",
        "journey": "onboarding",
        "source": ["interview_feedback"],
        "category": "assessment",
        "leakage_risk": "low"
    },

    "responsibility_delta": {
        "description": "Identifies differences between formal role responsibilities and Week-1 expectations.",
        "journey": "onboarding",
        "source": ["job_descriptions", "unsaid_expectations"],
        "category": "responsibility",
        "leakage_risk": "low"
    },

    # -------------------------------------------------
    # PROMOTION FEATURES
    # -------------------------------------------------

    "promotion_readiness_gap": {
        "description": "Measures the difference between current competencies and target-role requirements.",
        "journey": "promotion",
        "source": ["competency_matrices", "job_descriptions"],
        "category": "readiness",
        "leakage_risk": "high"
    },

    "appraisal_performance_trend": {
        "description": "Summarises historical appraisal performance over available review periods.",
        "journey": "promotion",
        "source": ["appraisals"],
        "category": "performance",
        "leakage_risk": "high"
    },

    "feedback_360_summary": {
        "description": "Summarises strengths and development areas from 360-degree feedback.",
        "journey": "promotion",
        "source": ["feedback_360"],
        "category": "assessment",
        "leakage_risk": "low"
    },

    # -------------------------------------------------
    # WORK-STACK / POC FEATURES
    # -------------------------------------------------

    "work_stack_skill_gap": {
        "description": "Identifies missing skills between the employee's current stack and target work stack.",
        "journey": "work_stack",
        "source": ["competency_matrices", "work_stack_requirements"],
        "category": "skill_gap",
        "leakage_risk": "low"
    },

    "poc_delivery_urgency": {
        "description": "Represents the urgency of required learning based on delivery deadlines and priority.",
        "journey": "work_stack",
        "source": ["poc_briefs", "project_delivery", "work_stack_requirements"],
        "category": "urgency",
        "leakage_risk": "low"
    },

    # -------------------------------------------------
    # WORKFORCE FEATURES
    # -------------------------------------------------

    "weekly_available_hours": {
        "description": "Represents weekly learning capacity from the schedule, adjusted for approved leave and active workload events.",
        "journey": "all",
        "source": ["employee_schedules", "leave_records", "workload_events"],
        "category": "capacity",
        "leakage_risk": "low"
    },

    "weekly_workload": {
        "description": "Captures scheduled working hours and temporary learning-capacity adjustments; it is not a measure of actual project workload.",
        "journey": "all",
        "source": ["employee_schedules", "workload_events"],
        "category": "capacity",
        "leakage_risk": "low"
    }
}


def display_feature_catalogue():

    print("\nFEATURE CATALOGUE")
    print("-" * 70)

    for feature_name, details in FEATURE_DEFINITIONS.items():

        print(f"\nFeature: {feature_name}")
        print(f"Journey: {details['journey']}")
        print(f"Description: {details['description']}")
        print(f"Sources: {', '.join(details['source'])}")
        print(f"Category: {details['category']}")
        print(f"Leakage risk: {details['leakage_risk']}")

    print("\nTOTAL FEATURES:", len(FEATURE_DEFINITIONS))


if __name__ == "__main__":
    display_feature_catalogue()

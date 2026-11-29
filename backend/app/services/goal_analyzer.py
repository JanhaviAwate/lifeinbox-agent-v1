'''
To extract user's goal and intent
Schema :
    goal,
    goal_type,
    intents,
    deadline_phrase,
    preferences,
    requires_research

GoalAnalysis is the structured goal output with above schema 

'''
# from langchain_openai import ChatOpenAI
# from langchain_google_genai import ChatGoogleGenerativeAI
from app.models.goal import GoalAnalysis
from app.services.llm_factory import get_structured_llm
from dotenv import load_dotenv

load_dotenv()

def get_goal_analyzer():
    return get_structured_llm(GoalAnalysis)


def analyze_goal(user_input: str) -> GoalAnalysis:
    analyzer = get_goal_analyzer()

    result = analyzer.invoke(
        [
            (
                "system",
                """
                You are the Goal Analyzer for LifeInbox.

                Extract the user's goal and intended actions.
                Classify the user's request into one or more intents.

                Use these intent values:

                - create_task: The user wants to add a single task,
                reminder, or deadline without asking for a detailed plan.

                - create_plan: The user wants a goal broken down into
                multiple actionable tasks with a schedule.

                - research: The user wants information or research
                without necessarily creating a plan.

                Important distinctions:

                1. "Add a deadline for my Agentic AI project this week"
                -> create_task

                2. "Remind me to work on my Agentic AI project this week"
                -> create_task

                3. "Plan my Agentic AI project for this week"
                -> create_plan

                4. "Break down my Agentic AI project into tasks and
                schedule them this week"
                -> create_plan

                Do not classify every project-related request as create_plan.

                Choose the intent based on what the user wants LifeInbox
                to do, not merely because the request mentions a project.
                Rules:
                - Do not create a plan yet.
                - Do not calculate dates.
                - Preserve the user's actual constraints.
                - Use multiple intents when appropriate.
                - Set requires_research to true when current or
                  external information would improve the answer.
                - Do not invent a deadline if none was provided.
                """,
            ),
            ("human", user_input),
        ]
    )

    return result

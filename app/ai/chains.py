from langchain_core.runnables import Runnable
from langchain_core.output_parsers import PydanticOutputParser
from app.ai.llm import get_llm
from app.ai.prompts import (
    CATEGORIZATION_PROMPT,
    RISK_PROMPT,
    QUERY_PROMPT,
    REPORT_PROMPT
)
from app.schemas.ai_schema import (
    AssetFilter,
    AICategorizationResult,
    AIRiskAssessmentResult,
    AIReportResult
)


def get_categorization_chain() -> Runnable:
    """
    Returns the LangChain chain for asset categorization.
    """
    parser = PydanticOutputParser(pydantic_object=AICategorizationResult)
    llm = get_llm()
    return CATEGORIZATION_PROMPT | llm | parser


def get_risk_assessment_chain() -> Runnable:
    """
    Returns the LangChain chain for risk assessment.
    """
    parser = PydanticOutputParser(pydantic_object=AIRiskAssessmentResult)
    llm = get_llm()
    return RISK_PROMPT | llm | parser


def get_query_chain() -> Runnable:
    """
    Returns the LangChain chain for natural language queries.
    """
    parser = PydanticOutputParser(pydantic_object=AssetFilter)
    llm = get_llm()
    return QUERY_PROMPT | llm | parser


def get_report_chain() -> Runnable:
    """
    Returns the LangChain chain for security reporting summary.
    """
    parser = PydanticOutputParser(pydantic_object=AIReportResult)
    llm = get_llm()
    return REPORT_PROMPT | llm | parser

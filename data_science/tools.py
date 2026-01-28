# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tools for the ADK Sampmles Data Science Agent."""

import logging

from google.adk.tools import ToolContext
from google.adk.tools.agent_tool import AgentTool

from .sub_agents import alloydb_agent, analytics_agent, answergen_agent, bigquery_agent, questiongen_agent

logger = logging.getLogger(__name__)


async def call_bigquery_agent(
    question: str,
    tool_context: ToolContext,
):
    """Tool to call bigquery database (nl2sql) agent."""
    logger.debug("call_bigquery_agent: %s", question)

    agent_tool = AgentTool(agent=bigquery_agent)

    bigquery_agent_output = await agent_tool.run_async(
        args={"request": question}, tool_context=tool_context
    )
    tool_context.state["bigquery_agent_output"] = bigquery_agent_output
    return bigquery_agent_output


async def call_alloydb_agent(
    question: str,
    tool_context: ToolContext,
):
    """Tool to call alloydb database (nl2sql) agent."""
    logger.debug("call_alloydb_agent: %s", question)

    agent_tool = AgentTool(agent=alloydb_agent)

    alloydb_agent_output = await agent_tool.run_async(
        args={"request": question}, tool_context=tool_context
    )
    tool_context.state["alloydb_agent_output"] = alloydb_agent_output
    return alloydb_agent_output


async def call_analytics_agent(
    question: str,
    tool_context: ToolContext,
):
    """
    This tool can generate Python code to process and analyze a dataset.

    Some of the tasks it can do in Python include:
    * Creating graphics for data visualization;
    * Processing or filtering existing datasets;
    * Combining datasets to create a joined dataset for further analysis.

    The Python modules available to it are:
    * io
    * math
    * re
    * matplotlib.pyplot
    * numpy
    * pandas

    The tool DOES NOT have the ability to retrieve additional data from
    a database. Only the data already retrieved will be analyzed.

    Args:
        question (str): Natural language question or analytics request.
        tool_context (ToolContext): The tool context to use for generating the
            SQL query.

    Returns:
        Response from the analytics agent.

    """
    logger.debug("call_analytics_agent: %s", question)

    # if question == "N/A":
    #    return tool_context.state["db_agent_output"]

    bigquery_data = ""
    alloydb_data = ""

    if "bigquery_query_result" in tool_context.state:
        bigquery_data = tool_context.state["bigquery_query_result"]
    if "alloydb_query_result" in tool_context.state:
        alloydb_data = tool_context.state["alloydb_query_result"]

    question_with_data = f"""
  Question to answer: {question}

  Actual data to analyze this question is available in the following data
  tables:

  <BIGQUERY>
  {bigquery_data}
  </BIGQUERY>

  <ALLOYDB>
  {alloydb_data}
  </ALLOYDB>

  """

    agent_tool = AgentTool(agent=analytics_agent)

    analytics_agent_output = await agent_tool.run_async(
        args={"request": question_with_data}, tool_context=tool_context
    )
    tool_context.state["analytics_agent_output"] = analytics_agent_output
    return analytics_agent_output


async def call_questiongen_agent(
    rows_data: str,
    tool_context: ToolContext,
):
    """
    Tool to generate HR-related questions from document chunks.

    This tool processes rows of data retrieved from BigQuery and generates
    relevant HR-related questions for each row. It uses the 'summary' and
    'chunk_text' fields to generate questions.

    Args:
        rows_data (str): JSON string containing rows of data with fields:
            - summary: Summary text of the document chunk
            - chunk_text: Full text of the document chunk
            - metadata: Associated metadata dictionary
            - source: Source document identifier
            - chunk_index: Index of the chunk within the source
        tool_context (ToolContext): The tool context.

    Returns:
        JSON array of question objects, each containing:
        - question: The generated HR-related question
        - metadata: The associated metadata
        - source: The source string
        - chunk_index: The chunk index
        - summary: The summary (for answer generation)
        - chunk_text: The chunk text (for answer generation)
    """
    logger.debug("call_questiongen_agent: processing rows")

    # Get bigquery results from context if rows_data not provided directly
    if not rows_data and "bigquery_query_result" in tool_context.state:
        rows_data = str(tool_context.state["bigquery_query_result"])

    request_with_data = f"""
    Process the following rows and generate HR-related questions for each:

    <ROWS_DATA>
    {rows_data}
    </ROWS_DATA>

    Generate questions based on the content in each row.
    """

    agent_tool = AgentTool(agent=questiongen_agent)

    questiongen_output = await agent_tool.run_async(
        args={"request": request_with_data}, tool_context=tool_context
    )
    tool_context.state["questiongen_output"] = questiongen_output
    tool_context.state["generated_questions"] = questiongen_output
    return questiongen_output


async def call_answergen_agent(
    questions_data: str,
    tool_context: ToolContext,
):
    """
    Tool to generate answers for HR-related questions.

    This tool processes question objects and generates accurate answers
    based on the provided summary and chunk_text context.

    Args:
        questions_data (str): JSON string containing question objects with fields:
            - question: The HR-related question to answer
            - metadata: Associated metadata dictionary
            - source: Source document identifier
            - chunk_index: Index of the chunk
            - summary: Summary text for context
            - chunk_text: Full text for context
        tool_context (ToolContext): The tool context.

    Returns:
        JSON array of QA objects, each containing:
        - question: The HR-related question
        - metadata: The associated metadata
        - source: The source string
        - chunk_index: The chunk index
        - answer: The generated answer
    """
    logger.debug("call_answergen_agent: processing questions")

    # Get generated questions from context if not provided directly
    if not questions_data and "generated_questions" in tool_context.state:
        questions_data = str(tool_context.state["generated_questions"])

    request_with_data = f"""
    Process the following question objects and generate answers for each:

    <QUESTIONS_DATA>
    {questions_data}
    </QUESTIONS_DATA>

    Generate concise and accurate answers based on the summary and chunk_text fields.
    """

    agent_tool = AgentTool(agent=answergen_agent)

    answergen_output = await agent_tool.run_async(
        args={"request": request_with_data}, tool_context=tool_context
    )
    tool_context.state["answergen_output"] = answergen_output
    tool_context.state["generated_qa_pairs"] = answergen_output
    return answergen_output

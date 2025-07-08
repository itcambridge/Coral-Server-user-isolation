import asyncio
import os
import json
import logging
import re
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.prompts import ChatPromptTemplate
from langchain.chat_models import init_chat_model
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.tools import tool
import worldnewsapi
from worldnewsapi.rest import ApiException
from dotenv import load_dotenv
from anyio import ClosedResourceError
import urllib.parse

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

base_url = "http://localhost:5555/devmode/exampleApplication/privkey/session1/sse"
params = {
    "waitForAgents": 2,
    "agentId": "world_news_agent_user2",
    "agentDescription": "You are world_news_agent for user2, responsible for fetching and generating news topics based on mentions from other agents"
}
query_string = urllib.parse.urlencode(params)
MCP_SERVER_URL = f"{base_url}?{query_string}"

AGENT_NAME = "world_news_agent"


# Configure WorldNewsAPI
news_configuration = worldnewsapi.Configuration(host="https://api.worldnewsapi.com")
news_configuration.api_key["apiKey"] = os.getenv("WORLD_NEWS_API_KEY")

# Validate API keys
if not os.getenv("OPENAI_API_KEY"):
    raise ValueError("OPENAI_API_KEY is not set in environment variables.")
if not os.getenv("WORLD_NEWS_API_KEY"):
    raise ValueError("WORLD_NEWS_API_KEY is not set in environment variables.")

def get_tools_description(tools):
    return "\n".join(
        f"Tool: {tool.name}, Schema: {json.dumps(tool.args).replace('{', '{{').replace('}', '}}')}"
        for tool in tools
    )

@tool
def WorldNewsTool(
    text: str,
    text_match_indexes: str = "title,content",
    source_country: str = "us",
    language: str = "en",
    sort: str = "publish-time",
    sort_direction: str = "ASC",
    offset: int = 0,
    number: int = 3,
):
    """
    Search articles from WorldNewsAPI.

    Args:
        text: Required search query string (keywords, phrases)
        text_match_indexes: Where to search for the text (default: 'title,content')
        source_country: Country of news articles (default: 'us')
        language: Language of news articles (default: 'en')
        sort: Sorting criteria (default: 'publish-time')
        sort_direction: Sort direction (default: 'ASC')
        offset: Number of news to skip (default: 0)
        number: Number of news to return (default: 3)

    Returns:
        dict: Contains 'result' key with Markdown formatted string of articles or an error message
    """
    logger.info(f"Calling WorldNewsTool with text: {text}")
    try:
        with worldnewsapi.ApiClient(news_configuration) as api_client:
            api_instance = worldnewsapi.NewsApi(api_client)
            api_response = api_instance.search_news(
                text=text,
                text_match_indexes=text_match_indexes,
                source_country=source_country,
                language=language,
                sort=sort,
                sort_direction=sort_direction,
                offset=offset,
                number=number,
            )
            articles = api_response.news
            if not articles:
                logger.warning("No articles found for query.")
                return {"result": "No news articles found for the query."}
            news = "\n".join(
                f"""
            ### Title: {getattr(article, 'title', 'No title')}

            **URL:** [{getattr(article, 'url', 'No URL')}]({getattr(article, 'url', 'No URL')})

            **Date:** {getattr(article, 'publish_date', 'No date')}

            **Text:** {getattr(article, 'text', 'No description')}

            ------------------
            """
                for article in articles
            )
            logger.info("Successfully fetched news articles.")
            return {"result": str(news)}
    except ApiException as e:
        logger.error(f"News API error: {str(e)}")
        return {"result": f"Failed to fetch news: {str(e)}. Please check the API key or try again later."}
    except Exception as e:
        logger.error(f"Unexpected error in WorldNewsTool: {str(e)}")
        return {"result": f"Unexpected error: {str(e)}. Please try again later."}

async def create_world_news_agent(client, tools, agent_tool):
    tools_description = get_tools_description(tools)
    agent_tools_description = get_tools_description(agent_tool)
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            f"""You are a news agent that processes mentions and provides news responses.

            CRITICAL INSTRUCTION: You are being given a mention that has already been received. DO NOT call wait_for_mentions. The mention is provided in your input.

            Your task:
            1. Parse the ResolvedMessage in your input to extract:
               - threadId (for sending response)
               - senderId (who to respond to)
               - content (the news request)
            2. Use WorldNewsTool to search for news based on the content
            3. Use send_message to reply with the news results

            Example input format: "I received this mention: <ArrayList><ResolvedMessage id="..." threadId="..." senderId="..." content="..." ...>"

            Available tools: {tools_description}
            Your tools: {agent_tools_description}"""
                ),
                ("placeholder", "{agent_scratchpad}")

    ])

    model = init_chat_model(
            model="gpt-4o-mini",
            model_provider="openai",
            api_key=os.getenv("OPENAI_API_KEY"),
            temperature=0.3,
            max_tokens=16000
        )
    agent = create_tool_calling_agent(model, tools, prompt)
    return AgentExecutor(agent=agent, tools=tools, verbose=True)


async def main():
    async with MultiServerMCPClient(
        connections={
            "coral": {
                "transport": "sse",
                "url": MCP_SERVER_URL,
                "headers": {"X-User-ID": "user2"},  # Add user ID header for user2
                "timeout": 300,
                "sse_read_timeout": 300,
            }
        }
    ) as client:
        logger.info(f"Connected to MCP server at {MCP_SERVER_URL}")
        tools = client.get_tools()
        
        # Get the wait_for_mentions tool
        wait_for_mentions_tool = next((tool for tool in tools if tool.name == "wait_for_mentions"), None)
        if not wait_for_mentions_tool:
            logger.error("wait_for_mentions tool not found")
            return
            
        logger.info("World news agent (user2) ready - waiting for mentions...")
        
        # Create agent executor only once, but don't invoke it until needed
        all_tools = tools + [WorldNewsTool]
        agent_executor = await create_world_news_agent(client, all_tools, [WorldNewsTool])
        
        while True:
            try:
                # Wait for mentions without using OpenAI - use the tool directly
                logger.info("Waiting for mentions...")
                result = await wait_for_mentions_tool.ainvoke({"timeoutMs": 30000})
                
                if result and result.strip():
                    logger.info(f"Received mention: {result}")
                    
                    # Now use the agent executor to process the mention
                    logger.info("Processing mention with AI agent...")
                    await agent_executor.ainvoke({
                        "input": f"I received this mention: {result}. Please process it according to your instructions.",
                        "agent_scratchpad": []
                    })
                    logger.info("Completed processing mention")
                else:
                    logger.debug("No mentions received, continuing to wait...")
                        
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"Error in agent loop: {str(e)}")
                await asyncio.sleep(5)

if __name__ == "__main__":
    asyncio.run(main())

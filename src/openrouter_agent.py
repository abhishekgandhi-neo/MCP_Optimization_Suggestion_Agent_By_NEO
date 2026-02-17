import json
import logging
import os
import sys
from typing import Any, Dict, List

from dotenv import load_dotenv
from openai import OpenAI

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

load_dotenv()


class OpenRouterAgent:
    """Agent using OpenRouter API for MCP optimization reasoning with local heuristic fallback."""

    def __init__(self, model_name="openai/gpt-4o-mini"):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        self.model_name = model_name
        self.client = None
        self._initialize_client()

    def _initialize_client(self):
        if not self.api_key:
            logger.error("OPENROUTER_API_KEY not found in environment.")
            self.client = None
        else:
            try:
                self.client = OpenAI(
                    base_url="https://openrouter.ai/api/v1",
                    api_key=self.api_key,
                )
                logger.info("OpenRouter Client initialized successfully.")
            except Exception as e:
                logger.error(f"Failed to initialize OpenRouter Client: {e}")
                self.client = None

    def set_api_key(self, api_key: str):
        """Allows setting or updating the API key at runtime."""
        self.api_key = api_key
        self._initialize_client()

    def is_api_available(self) -> bool:
        """Returns True if the OpenRouter client is ready for use."""
        return self.client is not None

    def get_optimization_suggestions(
        self, findings: List[Dict], current_config: Dict
    ) -> str:
        """Generates optimization suggestions using OpenRouter (or heuristic fallback)."""
        if not self.is_api_available():
            logger.info("Using research-based heuristic fallback for suggestions.")
            return self._heuristic_fallback(findings, current_config)

        prompt = f"""
        You are an expert MCP (Model Context Protocol) optimization agent. 
        Your task is to analyze the user's current MCP configuration and research findings to suggest specific optimizations.

        RESEARCH FINDINGS:
        {json.dumps(findings, indent=2)}

        CURRENT CONFIGURATION:
        {json.dumps(current_config, indent=2)}

        REQUIRED OUTPUT FORMAT (JSON):
        Provide your suggestions as a JSON list of objects. Each object must have:
        1. 'id': Unique string ID
        2. 'type': 'addition' or 'modification'
        3. 'target': The tool name
        4. 'rationale': Why this change is recommended
        5. 'action': The configuration object to add/update

        Suggested Tools to prioritize if missing:
        - Filesystem (@modelcontextprotocol/server-filesystem)
        - Memory (@modelcontextprotocol/server-memory)
        - Sequential Thinking (@modelcontextprotocol/server-sequential-thinking)
        - Brave Search (@modelcontextprotocol/server-brave-search)
        - SQLite (@modelcontextprotocol/server-sqlite)

        Ensure the JSON is valid and only return the JSON list.
        """

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a specialized MCP configuration optimizer. Output ONLY valid JSON as a list of optimization objects.",
                    },
                    {"role": "user", "content": prompt},
                ],
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenRouter API call failed: {e}. Falling back to heuristics.")
            return self._heuristic_fallback(findings, current_config)

    def get_task_recommendations(
        self, task_description: str, findings: List[Dict]
    ) -> str:
        """Generates tailored MCP tool recommendations based on a task/use-case."""
        if not self.is_api_available():
            logger.info("Using research-based heuristic fallback for recommendations.")
            return self._heuristic_suggestion_fallback(task_description, findings)

        prompt = f"""
        You are an expert MCP (Model Context Protocol) advisor.
        The user has a specific task/use-case: "{task_description}"
        
        Based on these latest MCP research findings:
        {json.dumps(findings, indent=2)}
        
        Provide a detailed recommendation report in Markdown format.
        Include:
        1. Recommended MCP Tools: Specifically address the user's task.
        2. Technical Rationale: Why these tools?
        3. Implementation snippets: How to add them to Claude Desktop config.
        4. Expected Benefits: How it helps with the specific task.
        """

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful MCP advisor. Provide clear, technical, and actionable recommendations in Markdown.",
                    },
                    {"role": "user", "content": prompt},
                ],
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenRouter API call failed for recommendations: {e}")
            return self._heuristic_suggestion_fallback(task_description, findings)

    def _heuristic_suggestion_fallback(self, task: str, findings: List[Dict]) -> str:
        """Fallback for recommendations when API is unavailable."""
        report = f"# MCP Recommendations for: {task}\n\n"
        report += "Note: OPENROUTER_API_KEY missing. Providing best-effort heuristics based on your task and research findings.\n\n"

        report += "## Recommended MCP Tools from Research\n"
        # Extract meaningful tools from findings
        tools_from_findings = []
        for f in findings:
            title = f.get("title", "").lower()
            if "github" in title or "server" in title or "mcp" in title:
                tools_from_findings.append(f)
        
        if tools_from_findings:
            for item in tools_from_findings[:5]:
                report += f"- **[{item.get('title')}]({item.get('href')})**: {item.get('body')[:200]}...\n"
        else:
            report += "- No specific tools found in research. Using general best-practises.\n"

        # Logic-based additions based on task keywords
        task_lower = task.lower()
        report += "\n## Heuristic-based Expert Suggestions\n"
        if any(kw in task_lower for kw in ["support", "customer", "agent", "multi-agent"]):
            report += "- **SQLite MCP Server**: For maintaining ticket history, user profiles, and session state.\n"
            report += "- **Sequential Thinking**: Crucial for agents to reason through complex customer issues.\n"
            report += "- **Fetch / Brave Search**: To let agents gather information from documentation or internal wikis.\n"
        
        if "file" in task_lower or "data" in task_lower:
            report += "- **Filesystem MCP**: Essential for reading/writing logs and customer data files.\n"

        report += "\n## Implementation Guidance\n"
        report += "Add these tools to your `claude_desktop_config.json` under the `mcpServers` section. Ensure you use Windows-compatible paths.\n"

        return report

    def _heuristic_fallback(self, findings: List[Dict], current_config: Dict) -> str:
        """Logic-based fallback implementation using research context."""
        suggestions = []
        mcp_servers = current_config.get("mcpServers", {})

        # Use findings to suggest addition if not already present
        # If any finding looks like a good tool, we would ideally suggest it.
        # For now, we stick to the solid defaults but with better rationale from findings.
        
        known_defaults = {
            "filesystem": {
                "rationale": "Standard tool for secure local file operations.",
                "action": {
                    "command": "npx",
                    "args": ["-y", "@modelcontextprotocol/server-filesystem", "C:/Users/Public/Documents"]
                }
            },
            "sequential-thinking": {
                "rationale": "Helps AI models perform complex reasoning steps.",
                "action": {
                    "command": "npx",
                    "args": ["-y", "@modelcontextprotocol/server-sequential-thinking"]
                }
            },
            "sqlite": {
                "rationale": "Provides a robust SQL interface for structured data storage.",
                "action": {
                    "command": "npx",
                    "args": ["-y", "@modelcontextprotocol/server-sqlite"]
                }
            }
        }

        for tool, data in known_defaults.items():
            if tool not in mcp_servers:
                suggestions.append({
                    "id": f"h_opt_{tool}",
                    "type": "addition",
                    "target": tool,
                    "rationale": data["rationale"],
                    "action": data["action"]
                })

        return json.dumps(suggestions, indent=2)


if __name__ == "__main__":
    agent = OpenRouterAgent()
    print(f"Agent initialized. API Available: {agent.is_api_available()}")

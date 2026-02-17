import json
import os
import shutil
import logging
import sys
from typing import List, Dict

# Add src to path to find moved modules
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from research_module import ResearchModule
from openrouter_agent import OpenRouterAgent
from reporting_module import ReportingModule

# Configure logging
logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

class IntegratedOptimizationAgent:
    def __init__(self, config_path: str = 'claude_desktop_config.json'):
        self.config_path = config_path
        self.researcher = ResearchModule()
        self.ai_engine = OpenRouterAgent()
        self.reporter = ReportingModule(config_path=config_path)
        self._check_api_status()

    def _check_api_status(self):
        """Displays status of the AI engine and provides guidance if needed."""
        if not self.ai_engine.is_api_available():
            print("\n" + "!"*60)
            print("   WARNING: OPENROUTER_API_KEY NOT FOUND")
            print("!"*60)
            print("The agent will run in 'Heuristic Mode' using local logic and")
            print("search findings. For intelligent, context-aware suggestions,")
            print("please set your API key:")
            print("1. Create a .env file in this directory")
            print("2. Add: OPENROUTER_API_KEY=your_key_here")
            print("   (Or set it as an environment variable)")
            print("!"*60 + "\n")

    def run_optimization_flow(self, mcp_input: str):
        """
        Flow for MCP Optimization. 
        Prompts user for URL/Path and optimizes the config.
        """
        logger.info(f"Starting MCP Optimization Flow for: {mcp_input}")
        
        # Validation: check if input is a valid local file or a plausible URL
        is_path = os.path.exists(mcp_input)
        is_url = mcp_input.startswith("http")
        
        if not is_path and not is_url:
            logger.error(f"Invalid input: '{mcp_input}' is not a local file and doesn't look like a URL.")
            print(f"\n[ERROR] '{mcp_input}' could not be resolved. Please provide a valid file path or URL.")
            return

        # 1. Research
        logger.info(f"Step 1: Researching MCP server details for {mcp_input}...")
        findings = self.researcher.search_mcp_tools(queries=[f"MCP server {mcp_input}"])
        self.researcher.save_findings(findings)
        
        # 2. Analyze
        logger.info("Step 2: Analyzing Current Config with AI/Heuristics...")
        if not os.path.exists(self.config_path):
            logger.warning(f"Config file {self.config_path} not found. Creating a default one.")
            with open(self.config_path, 'w') as f:
                json.dump({"mcpServers": {}}, f, indent=2)

        with open(self.config_path, 'r') as f:
            try:
                current_config = json.load(f)
            except json.JSONDecodeError:
                logger.error(f"Failed to parse {self.config_path}. Ensure it is valid JSON.")
                return

        suggestions_json = self.ai_engine.get_optimization_suggestions(findings, current_config)
        
        try:
            suggestions_data = json.loads(suggestions_json)
            if isinstance(suggestions_data, dict):
                suggestions = suggestions_data.get("suggestions", [suggestions_data])
            else:
                suggestions = suggestions_data if isinstance(suggestions_data, list) else []
        except Exception as e:
            logger.error(f"Failed to parse suggestions: {e}")
            logger.info(f"Raw suggestions: {suggestions_json}")
            return

        # 3. Apply
        if not suggestions:
            logger.info("No new optimizations identified for current configuration.")
            print("\n[INFO] Your configuration is already optimized based on current findings.")
            # Still generate report to show what was analyzed
        else:
            logger.info(f"Step 3: Applying {len(suggestions)} Suggestions...")
            self.apply_suggestions(suggestions)
        
        # 4. Report
        logger.info("Step 4: Generating Optimization Report...")
        report_path = self.reporter.generate_report(output_path='optimization_report.md')
        logger.info(f"Optimization Complete. Report available at: {report_path}")

    def run_suggestion_flow(self, task_description: str):
        """
        Flow for MCP Suggestions based on a task/use-case.
        """
        logger.info(f"Starting MCP Suggestion Flow for task: {task_description}")
        
        # 1. Broad Research based on task
        logger.info(f"Step 1: Researching MCP tools for task: {task_description}...")
        findings = self.researcher.search_mcp_tools(queries=[f"MCP tools for {task_description}"])
        self.researcher.save_findings(findings)
        
        # 2. AI Recommendation
        logger.info("Step 2: Generating Tailored Recommendations...")
        recommendations = self.ai_engine.get_task_recommendations(task_description, findings)
        
        # 3. Save Report
        report_filename = "mcp_task_suggestions.md"
        with open(report_filename, 'w', encoding='utf-8') as f:
            f.write(recommendations)
        
        logger.info(f"Suggestion Flow Complete. Recommendation report saved to: {report_filename}")
        print("\n" + "="*60)
        print("   TAILORED MCP RECOMMENDATIONS")
        print("="*60)
        print(recommendations)
        print("="*60 + "\n")

    def apply_suggestions(self, suggestions: List[Dict]):
        if not os.path.exists(self.config_path):
            return
            
        # Create Backup
        timestamp = str(int(os.path.getmtime(self.config_path)))
        backup_path = f"{self.config_path}.bak_{timestamp}"
        shutil.copy2(self.config_path, backup_path)
        logger.info(f"Backup created at {backup_path}")
        
        with open(self.config_path, 'r') as f:
            config = json.load(f)
            
        if "mcpServers" not in config:
            config["mcpServers"] = {}
            
        applied_count = 0
        for sug in suggestions:
            try:
                target = sug.get("target")
                action = sug.get("action")
                # Handle cases where action might be a dict or a command string
                if not target or not action:
                    continue
                
                logger.info(f"Applying optimization: {sug.get('rationale', 'No rationale provided')}")
                config["mcpServers"][target] = action
                applied_count += 1
            except Exception as e:
                logger.error(f"Error applying suggestion: {e}")

        with open(self.config_path, 'w') as f:
            json.dump(config, f, indent=2)
        logger.info(f"Successfully applied {applied_count} optimizations to {self.config_path}")

def main():
    agent = IntegratedOptimizationAgent()
    
    while True:
        print("\n" + "="*50)
        print("   INTELLIGENT MCP OPTIMIZATION & SUGGESTION AGENT")
        print("="*50)
        print("1. MCP Optimization")
        print("   - Provide an MCP server URL or local path")
        print("   - Agent will research it and update your config")
        print("\n2. MCP Suggestion")
        print("   - Describe your specific task or use case")
        print("   - Agent will recommend the best MCP tools for you")
        print("\nQ. Quit")
        print("="*50)
        
        choice = input("\nSelect an option (1/2/Q): ").strip().upper()
        
        if choice == '1':
            mcp_input = input("Enter MCP server URL or local path: ").strip()
            if mcp_input:
                agent.run_optimization_flow(mcp_input)
            else:
                print("Error: Input cannot be empty.")
        elif choice == '2':
            task_input = input("Enter your task or use case: ").strip()
            if task_input:
                agent.run_suggestion_flow(task_input)
            else:
                print("Error: Task description cannot be empty.")
        elif choice == 'Q':
            print("Exiting...")
            break
        else:
            print("Invalid choice. Please select 1, 2, or Q.")

if __name__ == "__main__":
    main()

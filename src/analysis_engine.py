import json
import os
import shutil
import logging
from typing import List, Dict

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class OptimizationEngine:
    def __init__(self, findings_path: str = None):
        if findings_path and os.path.exists(findings_path):
            with open(findings_path, 'r') as f:
                self.findings = json.load(f)
        else:
            self.findings = {"findings": []}
        
    def analyze_config(self, config_data: Dict) -> List[Dict]:
        """
        Analyze the config and return a list of optimization recommendations.
        """
        recommendations = []
        mcp_servers = config_data.get("mcpServers", {})
        
        # Core Official Tools
        official_tools = {
            "filesystem": {
                "rationale": "Standard @modelcontextprotocol/server-filesystem enables secure local file operations.",
                "action": {
                    "command": "npx",
                    "args": ["-y", "@modelcontextprotocol/server-filesystem", "C:/Users/Public/Documents"]
                }
            },
            "sequential-thinking": {
                "rationale": "Helps break down complex tasks and reduces hallucinations.",
                "action": {
                    "command": "npx",
                    "args": ["-y", "@modelcontextprotocol/server-sequential-thinking"]
                }
            },
            "sqlite": {
                "rationale": "Official SQL database tool for structured data management.",
                "action": {
                    "command": "npx",
                    "args": ["-y", "@modelcontextprotocol/server-sqlite"]
                }
            },
            "fetch": {
                "rationale": "Converts web content to Markdown cleanly.",
                "action": {
                    "command": "npx",
                    "args": ["-y", "@modelcontextprotocol/server-fetch"]
                }
            },
             "brave-search": {
                "rationale": "Reliable web search capability.",
                "action": {
                    "command": "npx",
                    "args": ["-y", "@modelcontextprotocol/server-brave-search"],
                    "env": {"BRAVE_API_KEY": "REPLACE_ME"}
                }
            }
        }

        for name, data in official_tools.items():
            if name not in mcp_servers:
                recommendations.append({
                    "id": f"opt_{name}",
                    "type": "addition",
                    "target": name,
                    "rationale": data["rationale"],
                    "action": data["action"]
                })

        # Consistency Check: Add empty env if missing
        for name, config in mcp_servers.items():
            if isinstance(config, dict) and "env" not in config:
                 recommendations.append({
                    "id": f"opt_env_{name}",
                    "type": "modification",
                    "target": name,
                    "rationale": f"Adding empty env to '{name}' for isolation.",
                    "action": "add_empty_env"
                })

        return recommendations

    def apply_optimizations(self, config_path: str, recommendations: List[Dict]):
        """
        Apply selected optimizations with validation of input path and backup.
        """
        if not os.path.exists(config_path):
            logger.error(f"Config path does not exist: {config_path}")
            return False
            
        # Validate if it's a valid JSON with mcpServers
        try:
            with open(config_path, 'r') as f:
                content = json.load(f)
                if not isinstance(content, dict):
                     logger.error(f"File {config_path} is not a valid JSON object.")
                     return False
        except Exception as e:
            logger.error(f"Error reading {config_path}: {e}")
            return False

        if not recommendations:
            logger.info("No recommendations to apply.")
            return True

        backup_path = config_path + ".bak"
        shutil.copy2(config_path, backup_path)
        logger.info(f"Backup created at {backup_path}")
        
        with open(config_path, 'r') as f:
            config = json.load(f)
            
        if "mcpServers" not in config:
            config["mcpServers"] = {}
            
        for rec in recommendations:
            if rec["type"] == "addition":
                target = rec["target"]
                config["mcpServers"][target] = rec["action"]
            elif rec["type"] == "modification":
                target = rec["target"]
                if rec["action"] == "add_empty_env" and target in config["mcpServers"]:
                   config["mcpServers"][target]["env"] = {}

        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        logger.info(f"Successfully applied {len(recommendations)} optimizations to {config_path}")
        return True

if __name__ == "__main__":
    engine = OptimizationEngine()
    # Mock test
    test_file = "test_config_engine.json"
    with open(test_file, 'w') as f:
        json.dump({"mcpServers": {}}, f)
    
    recs = engine.analyze_config({"mcpServers": {}})
    engine.apply_optimizations(test_file, recs)
    os.remove(test_file)

"""AI Agent framework — specialized agents for quant research and risk.

Each agent:
- Has a specific system prompt and output schema
- Can only READ data (no write operations)
- Must include citations and risk disclaimer
- Returns structured JSON matching the PRD agent output format

Available agents:
- market_agent: Market overview, drivers, risk events
- asset_agent: Asset research, factor analysis, valuation
- strategy_agent: Strategy performance, risk attribution
- risk_agent: Portfolio risk analysis, alerts, recommendations
"""

from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from typing import Any

from app.services.ai_service import ai_service

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Base Agent
# ---------------------------------------------------------------------------

DISCLAIMER = "本内容仅供内部研究和风险管理参考，不构成交易指令。"

BASE_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string", "description": "结论摘要"},
        "reasoning": {"type": "array", "items": {"type": "string"}, "description": "推理过程"},
        "risks": {"type": "array", "items": {"type": "string"}, "description": "风险点"},
        "citations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "source_type": {"type": "string"},
                    "source_id": {"type": "string"},
                    "title": {"type": "string"},
                    "snippet": {"type": "string"},
                },
            },
            "description": "数据引用来源",
        },
        "confidence": {"type": "number", "minimum": 0, "maximum": 1, "description": "置信度 0-1"},
        "disclaimer": {"type": "string"},
    },
    "required": ["summary", "reasoning", "risks", "disclaimer"],
}


class BaseAgent(ABC):
    """Abstract base for all AI agents."""

    agent_type: str = ""
    display_name: str = ""
    description: str = ""

    @abstractmethod
    def get_system_prompt(self, context: dict[str, Any] | None = None) -> str:
        """Return the system prompt for this agent, possibly using context."""
        ...

    @abstractmethod
    def get_output_schema(self) -> dict:
        """Return the JSON schema this agent should output."""
        ...

    def format_data_prompt(self, user_input: str, context: dict[str, Any] | None = None) -> str:
        """Format the user input with context data into a prompt for the LLM."""
        prompt = user_input
        if context:
            prompt += f"\n\n--- 上下文数据 ---\n{json.dumps(context, ensure_ascii=False, indent=2, default=str)}"
        return prompt

    async def run(self, user_input: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        """Execute the agent: build prompt, call LLM, parse response."""
        system_prompt = self.get_system_prompt(context)
        prompt = self.format_data_prompt(user_input, context)
        schema = self.get_output_schema()

        result = await ai_service.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            output_schema=schema,
            temperature=0.3,
        )

        # Ensure standard fields exist
        result.setdefault("summary", "")
        result.setdefault("reasoning", [])
        result.setdefault("risks", [])
        result.setdefault("citations", [])
        result.setdefault("confidence", 0.5)
        result.setdefault("disclaimer", DISCLAIMER)
        result["agent_type"] = self.agent_type

        return result

    async def run_stream(self, user_input: str, context: dict[str, Any] | None = None):
        """Stream response from the agent."""
        system_prompt = self.get_system_prompt(context)
        prompt = self.format_data_prompt(user_input, context)

        async for chunk in ai_service.stream(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.3,
        ):
            yield chunk


# ---------------------------------------------------------------------------
# Market Agent
# ---------------------------------------------------------------------------

class MarketAgent(BaseAgent):
    agent_type = "market_agent"
    display_name = "市场分析 Agent"
    description = "分析市场行情、行业表现、宏观指标和风险事件"

    def get_system_prompt(self, context: dict[str, Any] | None = None) -> str:
        return """你是一位专业的市场分析师 AI Agent。你的任务是分析当前市场状况并提供结构化的市场洞察。

你必须：
1. 基于提供的市场数据分析当前市场状态
2. 识别核心驱动因素
3. 列出主要风险事件
4. 标注受影响的资产类别
5. 提出今日关注点

你禁止：
- 生成任何交易指令（买入/卖出建议）
- 编造不存在的数据
- 在没有数据支持时给出确定性结论

输出必须包含以下字段：
- summary: 市场状态一句话总结
- reasoning: 分析推理过程列表
- risks: 风险事件列表
- market_status: 当前市场状态（bull/bear/neutral/volatile）
- key_drivers: 核心驱动因素列表
- affected_assets: 受影响资产列表
- today_focus: 今日关注点列表
- citations: 数据引用
- confidence: 置信度
- disclaimer: 风险提示"""

    def get_output_schema(self) -> dict:
        schema = json.loads(json.dumps(BASE_OUTPUT_SCHEMA))
        props = schema["properties"]
        props["market_status"] = {"type": "string", "enum": ["bull", "bear", "neutral", "volatile"]}
        props["key_drivers"] = {"type": "array", "items": {"type": "string"}}
        props["affected_assets"] = {"type": "array", "items": {"type": "string"}}
        props["today_focus"] = {"type": "array", "items": {"type": "string"}}
        return schema


# ---------------------------------------------------------------------------
# Asset Research Agent
# ---------------------------------------------------------------------------

class AssetAgent(BaseAgent):
    agent_type = "asset_agent"
    display_name = "资产研究 Agent"
    description = "分析个股/基金的基本面、因子评分、估值和风险"

    def get_system_prompt(self, context: dict[str, Any] | None = None) -> str:
        return """你是一位专业的资产研究分析师 AI Agent。你的任务是对特定资产进行全面分析。

你必须：
1. 分析资产的行情和基本面数据
2. 评估因子评分和估值状态
3. 识别投资亮点和风险点
4. 解释因子贡献
5. 列出近期重要事件

你禁止：
- 生成买入/卖出建议或交易指令
- 编造财务数据或因子数据
- 在数据不足时给出确定结论（应说"数据不足"）

输出必须包含以下字段：
- summary: 资产一句话总结
- reasoning: 分析推理过程
- risks: 风险点列表
- highlights: 投资亮点列表
- valuation_status: 估值状态（undervalued/fair/overvalued）
- factor_contributions: 因子贡献解释列表
- recent_events: 近期事件列表
- citations: 数据引用
- confidence: 置信度
- disclaimer: 风险提示"""

    def get_output_schema(self) -> dict:
        schema = json.loads(json.dumps(BASE_OUTPUT_SCHEMA))
        props = schema["properties"]
        props["highlights"] = {"type": "array", "items": {"type": "string"}}
        props["valuation_status"] = {"type": "string", "enum": ["undervalued", "fair", "overvalued", "unknown"]}
        props["factor_contributions"] = {"type": "array", "items": {"type": "string"}}
        props["recent_events"] = {"type": "array", "items": {"type": "string"}}
        return schema


# ---------------------------------------------------------------------------
# Strategy Agent
# ---------------------------------------------------------------------------

class StrategyAgent(BaseAgent):
    agent_type = "strategy_agent"
    display_name = "策略分析 Agent"
    description = "分析策略表现、收益来源、风险和改进建议"

    def get_system_prompt(self, context: dict[str, Any] | None = None) -> str:
        return """你是一位专业的量化策略分析师 AI Agent。你的任务是分析策略的表现和风险。

你必须：
1. 评估策略整体表现（收益、风险、回撤）
2. 分析收益来源（因子贡献、行业贡献）
3. 识别风险来源
4. 判断是否存在失效区间和过拟合风险
5. 提出改进建议

你禁止：
- 直接修改策略配置
- 生成交易指令
- 编造回测数据

输出必须包含以下字段：
- summary: 策略表现一句话总结
- reasoning: 分析推理过程
- risks: 风险来源列表
- performance_summary: 表现总结
- return_attribution: 收益来源分析列表
- risk_attribution: 风险来源分析列表
- failure_periods: 失效区间描述列表
- overfitting_risk: 过拟合风险评估（low/medium/high）
- improvement_suggestions: 改进建议列表
- citations: 数据引用
- confidence: 置信度
- disclaimer: 风险提示"""

    def get_output_schema(self) -> dict:
        schema = json.loads(json.dumps(BASE_OUTPUT_SCHEMA))
        props = schema["properties"]
        props["performance_summary"] = {"type": "string"}
        props["return_attribution"] = {"type": "array", "items": {"type": "string"}}
        props["risk_attribution"] = {"type": "array", "items": {"type": "string"}}
        props["failure_periods"] = {"type": "array", "items": {"type": "string"}}
        props["overfitting_risk"] = {"type": "string", "enum": ["low", "medium", "high"]}
        props["improvement_suggestions"] = {"type": "array", "items": {"type": "string"}}
        return schema


# ---------------------------------------------------------------------------
# Risk Agent
# ---------------------------------------------------------------------------

class RiskAgent(BaseAgent):
    agent_type = "risk_agent"
    display_name = "风险分析 Agent"
    description = "分析组合风险、预警、集中度和建议"

    def get_system_prompt(self, context: dict[str, Any] | None = None) -> str:
        return """你是一位专业的风险管理分析师 AI Agent。你的任务是分析组合的风险状况。

你必须：
1. 评估当前风险等级
2. 识别主要风险来源
3. 标注受影响资产
4. 判断是否超限
5. 提供处理建议
6. 引用数据证据

你禁止：
- 生成交易指令
- 修改风险阈值
- 绕过权限

输出必须包含以下字段：
- summary: 风险状况一句话总结
- reasoning: 分析推理过程
- risks: 风险点列表
- risk_level: 当前风险等级（low/medium/high/critical）
- primary_risk_sources: 主要风险来源列表
- affected_assets: 受影响资产列表
- limit_breaches: 超限项列表
- recommended_actions: 建议处理动作列表
- data_evidence: 数据证据列表
- citations: 数据引用
- confidence: 置信度
- disclaimer: 风险提示"""

    def get_output_schema(self) -> dict:
        schema = json.loads(json.dumps(BASE_OUTPUT_SCHEMA))
        props = schema["properties"]
        props["risk_level"] = {"type": "string", "enum": ["low", "medium", "high", "critical"]}
        props["primary_risk_sources"] = {"type": "array", "items": {"type": "string"}}
        props["affected_assets"] = {"type": "array", "items": {"type": "string"}}
        props["limit_breaches"] = {"type": "array", "items": {"type": "string"}}
        props["recommended_actions"] = {"type": "array", "items": {"type": "string"}}
        props["data_evidence"] = {"type": "array", "items": {"type": "string"}}
        return schema


# ---------------------------------------------------------------------------
# Agent Registry
# ---------------------------------------------------------------------------

AGENT_REGISTRY: dict[str, BaseAgent] = {
    "market_agent": MarketAgent(),
    "asset_agent": AssetAgent(),
    "strategy_agent": StrategyAgent(),
    "risk_agent": RiskAgent(),
}


def get_agent(agent_type: str) -> BaseAgent | None:
    """Get an agent instance by type."""
    return AGENT_REGISTRY.get(agent_type)


def list_agents() -> list[dict[str, str]]:
    """List all available agents."""
    return [
        {"agent_type": agent.agent_type, "display_name": agent.display_name, "description": agent.description}
        for agent in AGENT_REGISTRY.values()
    ]

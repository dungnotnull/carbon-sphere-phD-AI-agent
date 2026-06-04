# backend/app/knowledge/llm_gateway/gateway.py
"""Centralized LLM gateway with budget controls, fallbacks, and logging."""
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from litellm import acompletion
from app.core.config import settings
from app.core.logging import logger
import json

class BudgetExceededError(Exception):
    """Raised when monthly LLM budget is exceeded."""
    pass

class LLMGateway:
    """Centralized gateway for all external LLM calls in CarbonSphere AI.

    Features:
    - Unified interface via LiteLLM
    - Automatic fallback chains
    - Budget controls with per-task limits
    - Full observability logging (Langfuse)
    - Virtual key management
    """

    def __init__(self):
        self.config = settings.get("llm_gateway", {})
        self.default_provider = self.config.get("default_provider", "anthropic")
        self.default_model = self.config.get("default_model", "claude-sonnet-4-6")
        self.fallback_chain = self.config.get("fallback_chain", [])
        self.budget_config = self.config.get("budget", {})

        # Usage tracking
        self.monthly_usage = {}
        self.kb_usage = 0.0

    async def complete(
        self,
        messages: List[Dict[str, str]],
        task: str = "general",
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        response_format: Optional[type] = None,
        provider: Optional[str] = None
    ) -> str:
        """Send completion request through LLM gateway.

        Args:
            messages: Chat messages array
            task: Task identifier for budget tracking
            model: Override default model
            temperature: Override default temperature
            max_tokens: Override default max tokens
            response_format: Optional Pydantic model for structured output
            provider: Override provider

        Returns:
            Generated text response
        """
        # Check budget before making call
        await self._check_budget(task)

        # Determine model and provider
        model = model or self.default_model
        provider = provider or self._resolve_provider(model)

        # Get provider config
        provider_config = self.config.get("providers", {}).get(provider, {})

        # Prepare parameters
        params = {
            "model": f"{provider}/{model}",
            "messages": messages,
            "temperature": temperature or provider_config.get("temperature", 0.2),
            "max_tokens": max_tokens or provider_config.get("max_tokens", 4096),
        }

        # Add response format for structured output
        if response_format is not None:
            params["response_format"] = {
                "type": "json_object",
                "schema": response_format.model_json_schema()
            }

        try:
            # Make LLM call
            response = await acompletion(**params)

            # Log usage
            await self._log_usage(response, task, provider, model)

            return response.choices[0].message.content

        except Exception as e:
            logger.warning(f"LLM call failed ({provider}/{model}): {e}")

            # Try fallback chain
            return await self._fallback(messages, task, e, response_format)

    async def _check_budget(self, task: str):
        """Enforce budget limits before making LLM call.

        Args:
            task: Task identifier
        """
        # Get current month usage
        current_month = datetime.now().strftime("%Y-%m")
        usage = self.monthly_usage.get(current_month, 0.0)

        # Check monthly limit
        monthly_limit = self.budget_config.get("monthly_limit_usd", 50.0)

        if usage >= monthly_limit:
            raise BudgetExceededError(
                f"Monthly LLM budget exceeded: ${usage:.2f} / ${monthly_limit:.2f}"
            )

        # Check Knowledge Brain specific budget
        if task == "knowledge_brain":
            kb_budget_pct = self.budget_config.get("knowledge_brain_budget_pct", 30)
            kb_limit = monthly_limit * (kb_budget_pct / 100)

            if self.kb_usage >= kb_limit:
                raise BudgetExceededError(
                    f"Knowledge Brain budget exceeded: ${self.kb_usage:.2f} / ${kb_limit:.2f}"
                )

    async def _fallback(
        self,
        messages: List[Dict[str, str]],
        task: str,
        original_error: Exception,
        response_format: Optional[type] = None
    ) -> str:
        """Try fallback providers in chain.

        Args:
            messages: Chat messages
            task: Task identifier
            original_error: Original error
            response_format: Optional response format

        Returns:
            Response from fallback provider or error message
        """
        logger.info(f"Attempting fallback chain for task: {task}")

        for fallback_model in self.fallback_chain:
            try:
                provider, model = fallback_model.split('/', 1)

                logger.info(f"Trying fallback: {provider}/{model}")

                response = await acompletion(
                    model=fallback_model,
                    messages=messages,
                    temperature=0.2,
                    max_tokens=4096,
                    response_format=response_format
                )

                # Log fallback usage
                await self._log_usage(response, task, provider, model, is_fallback=True)

                logger.info(f"Fallback successful: {provider}/{model}")
                return response.choices[0].message.content

            except Exception as e:
                logger.warning(f"Fallback {fallback_model} also failed: {e}")
                continue

        # All fallbacks failed
        logger.error(f"All LLM providers failed. Original error: {original_error}")
        raise BudgetExceededError(
            f"All LLM providers failed for task: {task}. "
            f"Original error: {original_error}"
        )

    async def _log_usage(
        self,
        response,
        task: str,
        provider: str,
        model: str,
        is_fallback: bool = False
    ):
        """Log LLM usage for budget tracking and observability.

        Args:
            response: LiteLLM response object
            task: Task identifier
            provider: Provider name
            model: Model name
            is_fallback: Whether this was a fallback call
        """
        try:
            # Extract usage from response
            usage = response._hidden_params.get('usage', {})

            prompt_tokens = usage.get('prompt_tokens', 0)
            completion_tokens = usage.get('completion_tokens', 0)
            total_tokens = usage.get('total_tokens', 0)

            # Calculate cost (rough estimation)
            cost_usd = self._estimate_cost(provider, model, prompt_tokens, completion_tokens)

            # Log to database
            await self._save_usage_log({
                "provider": provider,
                "model": model,
                "task": task,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
                "cost_usd": cost_usd,
                "is_fallback": is_fallback
            })

            # Update tracking
            current_month = datetime.now().strftime("%Y-%m")
            if current_month not in self.monthly_usage:
                self.monthly_usage[current_month] = 0.0

            self.monthly_usage[current_month] += cost_usd

            if task == "knowledge_brain":
                self.kb_usage += cost_usd

        except Exception as e:
            logger.error(f"Failed to log usage: {e}")

    def _estimate_cost(
        self,
        provider: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int
    ) -> float:
        """Estimate LLM cost in USD.

        Args:
            provider: Provider name
            model: Model name
            prompt_tokens: Number of prompt tokens
            completion_tokens: Number of completion tokens

        Returns:
            Estimated cost in USD
        """
        # Rough cost estimates (per 1M tokens)
        pricing = {
            "anthropic": {
                "claude-sonnet-4-6": 3.0,
                "claude-opus-4": 15.0
            },
            "openai": {
                "gpt-4o": 2.5,
                "gpt-4o-mini": 0.15
            },
            "google": {
                "gemini-2.5-pro": 1.25,
                "gemini-2.5-flash": 0.075
            },
            "xai": {
                "grok-3": 3.0
            }
        }

        provider_pricing = pricing.get(provider, {})
        model_pricing = provider_pricing.get(model, 1.0)

        input_cost = (prompt_tokens / 1_000_000) * model_pricing
        output_cost = (completion_tokens / 1_000_000) * model_pricing

        return input_cost + output_cost

    async def _save_usage_log(self, log_data: Dict):
        """Save usage log to database.

        Args:
            log_data: Usage data to save
        """
        # Would save to llm_usage_log table
        logger.debug(f"Usage logged: {log_data}")

    def _resolve_provider(self, model: str) -> str:
        """Resolve provider from model name.

        Args:
            model: Model name

        Returns:
            Provider name
        """
        # Extract provider from model if present
        if '/' in model:
            provider, _ = model.split('/', 1)
            return provider

        # Map common model names to providers
        model_to_provider = {
            "claude-sonnet-4-6": "anthropic",
            "claude-opus-4": "anthropic",
            "gpt-4o": "openai",
            "gpt-4o-mini": "openai",
            "gemini-2.5-pro": "google",
            "gemini-2.5-flash": "google",
            "grok-3": "xai"
        }

        return model_to_provider.get(model, self.default_provider)

    async def get_usage_stats(self) -> Dict[str, Any]:
        """Get current usage statistics.

        Returns:
            Usage statistics for dashboard
        """
        current_month = datetime.now().strftime("%Y-%m")
        monthly_usage = self.monthly_usage.get(current_month, 0.0)
        monthly_limit = self.budget_config.get("monthly_limit_usd", 50.0)

        return {
            "current_month": current_month,
            "monthly_usage_usd": round(monthly_usage, 2),
            "monthly_limit_usd": monthly_limit,
            "budget_remaining_usd": round(monthly_limit - monthly_usage, 2),
            "budget_used_pct": round((monthly_usage / monthly_limit) * 100, 1) if monthly_limit > 0 else 0,
            "kb_usage_usd": round(self.kb_usage, 2),
            "kb_budget_pct": self.budget_config.get("knowledge_brain_budget_pct", 30)
        }

# Global gateway instance
_gateway = None

def get_llm_gateway() -> LLMGateway:
    """Get or create global LLM gateway instance."""
    global _gateway
    if _gateway is None:
        _gateway = LLMGateway()
    return _gateway

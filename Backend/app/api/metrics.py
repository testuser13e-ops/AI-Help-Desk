"""
Metrics and analytics API endpoints
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta
from app.services.metrics_service import MetricsService

router = APIRouter()


class MetricSummary(BaseModel):
    """Metric summary response"""
    deflectionRate: float
    totalTickets: int
    ticketsByTier: dict
    ticketsBySeverity: dict
    guardrailActivations: int
    escalationCount: int
    conversationVolume: int
    mostCommonIssues: List[dict]


class TrendData(BaseModel):
    """Trend data point"""
    date: str
    value: float
    label: str


class TrendsResponse(BaseModel):
    """Trends response"""
    deflectionRate: List[TrendData]
    ticketVolume: List[TrendData]
    guardrailActivations: List[TrendData]
    escalations: List[TrendData]


def get_metrics_service():
    return MetricsService()


@router.get("/summary")
async def get_summary(
    metrics_service: MetricsService = Depends(get_metrics_service)
):
    """Get summary metrics"""
    try:
        summary = await metrics_service.get_summary()
        return MetricSummary(**summary)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving summary: {str(e)}")


@router.get("/trends")
async def get_trends(
    days: int = 30,
    metrics_service: MetricsService = Depends(get_metrics_service)
):
    """Get trend data for the specified number of days"""
    try:
        trends = await metrics_service.get_trends(days=days)
        return TrendsResponse(**trends)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving trends: {str(e)}")


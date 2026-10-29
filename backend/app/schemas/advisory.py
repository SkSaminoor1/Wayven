from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class AdvisorySeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AdvisoryCategory(str, Enum):
    EXPRESSWAY_BAN = "expressway_ban"
    GHAT_CAUTION = "ghat_caution"
    WILDLIFE_CURFEW = "wildlife_curfew"
    MONSOON_HAZARD = "monsoon_hazard"
    REMOTE_STRETCH = "remote_stretch"
    TOLL_NOTICE = "toll_notice"
    HIGH_ALTITUDE = "high_altitude"
    SPEED_MONITORING = "speed_monitoring"


class AdvisoryItem(BaseModel):
    severity: AdvisorySeverity
    category: AdvisoryCategory
    title: str
    message: str
    action_item: Optional[str] = None


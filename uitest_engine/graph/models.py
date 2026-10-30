"""State Machine and Graph Models for UI Workflows."""

from enum import Enum
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field


class InputType(str, Enum):
    TEXT = "text"
    EMAIL = "email"
    PASSWORD = "password"
    NUMBER = "number"
    SELECT = "select"
    RADIO = "radio"
    CHECKBOX = "checkbox"
    FILE_UPLOAD = "file_upload"
    TEXTAREA = "textarea"


class FormField(BaseModel):
    field_id: str
    label: str
    selector: str  # WAI-ARIA role/label or test-id
    input_type: InputType = InputType.TEXT
    required: bool = True
    valid_value: Any
    invalid_values: List[Any] = Field(default_factory=list)
    boundary_values: List[Any] = Field(default_factory=list)


class WizardStep(BaseModel):
    step_id: str
    step_number: int
    title: str
    url_route: Optional[str] = None
    container_selector: Optional[str] = None
    fields: List[FormField] = Field(default_factory=list)
    next_button_selector: Optional[str] = "button:has-text('Next')"
    back_button_selector: Optional[str] = "button:has-text('Back')"
    submit_button_selector: Optional[str] = "button:has-text('Submit')"
    expected_step_heading: Optional[str] = None


class PathType(str, Enum):
    HAPPY_PATH = "happy_path"
    VALIDATION_BOUNDARY = "validation_boundary"
    REVERSAL_INTEGRITY = "reversal_integrity"
    DRAFT_PERSISTENCE = "draft_persistence"
    DOUBLE_SUBMIT_RACE = "double_submit_race"


class ActionType(str, Enum):
    NAVIGATE = "navigate"
    FILL_FIELD = "fill_field"
    CLICK_NEXT = "click_next"
    CLICK_BACK = "click_back"
    CLICK_SUBMIT = "click_submit"
    DOUBLE_CLICK_SUBMIT = "double_click_submit"
    ASSERT_ERROR = "assert_error"
    ASSERT_STEP = "assert_step"
    RELOAD_PAGE = "reload_page"


class StepAction(BaseModel):
    action_type: ActionType
    target_selector: Optional[str] = None
    value: Optional[Any] = None
    expected_condition: Optional[str] = None
    description: str


class GeneratedTestPath(BaseModel):
    path_id: str
    workflow_id: str
    path_type: PathType
    description: str
    actions: List[StepAction] = Field(default_factory=list)


class WorkflowGraph(BaseModel):
    workflow_id: str
    name: str
    description: str
    entry_url: str
    steps: List[WizardStep] = Field(default_factory=list)
    completion_selector: Optional[str] = None

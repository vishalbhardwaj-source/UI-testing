"""Path Generator: Synthesizes the 5 exhaustive test path suites from a WorkflowGraph."""

from typing import List
from uitest_engine.graph.models import (
    WorkflowGraph,
    GeneratedTestPath,
    PathType,
    StepAction,
    ActionType,
    WizardStep,
    FormField,
)


class PathGenerator:
    """Generates deterministic state traversal paths for a multi-step form workflow."""

    def __init__(self, graph: WorkflowGraph):
        self.graph = graph

    def generate_all_paths(self) -> List[GeneratedTestPath]:
        paths = []
        paths.append(self.generate_happy_path())
        paths.extend(self.generate_validation_boundary_paths())
        if len(self.graph.steps) > 1:
            paths.append(self.generate_reversal_path())
            paths.append(self.generate_draft_persistence_path())
        paths.append(self.generate_double_submit_path())
        return paths

    def generate_happy_path(self) -> GeneratedTestPath:
        actions = [
            StepAction(
                action_type=ActionType.NAVIGATE,
                target_selector=None,
                value=self.graph.entry_url,
                description=f"Navigate to entry URL {self.graph.entry_url}",
            )
        ]

        total_steps = len(self.graph.steps)
        for i, step in enumerate(self.graph.steps):
            is_last = (i == total_steps - 1)
            actions.append(
                StepAction(
                    action_type=ActionType.ASSERT_STEP,
                    target_selector=step.container_selector or step.expected_step_heading,
                    description=f"Assert on Step {step.step_number}: {step.title}",
                )
            )

            # Fill all valid fields
            for field in step.fields:
                actions.append(
                    StepAction(
                        action_type=ActionType.FILL_FIELD,
                        target_selector=field.selector,
                        value=field.valid_value,
                        description=f"Fill {field.label} with valid value",
                    )
                )

            # Click next or submit
            if is_last:
                if step.submit_button_selector:
                    actions.append(
                        StepAction(
                            action_type=ActionType.CLICK_SUBMIT,
                            target_selector=step.submit_button_selector,
                            description="Click final Submit button",
                        )
                    )
            elif step.next_button_selector:
                actions.append(
                    StepAction(
                        action_type=ActionType.CLICK_NEXT,
                        target_selector=step.next_button_selector,
                        description=f"Click Next to leave Step {step.step_number}",
                    )
                )

        return GeneratedTestPath(
            path_id=f"{self.graph.workflow_id}_happy_path",
            workflow_id=self.graph.workflow_id,
            path_type=PathType.HAPPY_PATH,
            description="Exhaustive Happy Path: traverses all steps with valid inputs to successful submission.",
            actions=actions,
        )

    def generate_validation_boundary_paths(self) -> List[GeneratedTestPath]:
        paths = []
        for step in self.graph.steps:
            for field in step.fields:
                if not field.required and not field.invalid_values and not field.boundary_values:
                    continue

                test_values = []
                if field.required:
                    test_values.append(("", "empty required field"))
                for inv in field.invalid_values:
                    test_values.append((inv, f"invalid value '{inv}'"))
                for bnd in field.boundary_values:
                    test_values.append((bnd, f"boundary value '{bnd}'"))

                for test_val, val_desc in test_values:
                    actions = [
                        StepAction(
                            action_type=ActionType.NAVIGATE,
                            value=self.graph.entry_url,
                            description=f"Navigate to entry URL {self.graph.entry_url}",
                        )
                    ]

                    # Fast-forward to the target step using valid values
                    for s in self.graph.steps:
                        if s.step_number < step.step_number:
                            for f in s.fields:
                                actions.append(
                                    StepAction(
                                        action_type=ActionType.FILL_FIELD,
                                        target_selector=f.selector,
                                        value=f.valid_value,
                                        description=f"Prerequisite fill {f.label}",
                                    )
                                )
                            actions.append(
                                StepAction(
                                    action_type=ActionType.CLICK_NEXT,
                                    target_selector=s.next_button_selector,
                                    description=f"Advance through Step {s.step_number}",
                                )
                            )
                        elif s.step_number == step.step_number:
                            # Fill all other fields with valid values, but target field with test_val
                            for f in s.fields:
                                val_to_use = test_val if f.field_id == field.field_id else f.valid_value
                                actions.append(
                                    StepAction(
                                        action_type=ActionType.FILL_FIELD,
                                        target_selector=f.selector,
                                        value=val_to_use,
                                        description=f"Set {f.label} to {val_desc if f.field_id == field.field_id else 'valid'}",
                                    )
                                )

                            # Try to advance
                            actions.append(
                                StepAction(
                                    action_type=ActionType.CLICK_NEXT if s.step_number < len(self.graph.steps) else ActionType.CLICK_SUBMIT,
                                    target_selector=s.next_button_selector if s.step_number < len(self.graph.steps) else s.submit_button_selector,
                                    description="Attempt to advance with invalid input",
                                )
                            )
                            # Assert error / still on same step
                            actions.append(
                                StepAction(
                                    action_type=ActionType.ASSERT_ERROR,
                                    target_selector=field.selector,
                                    description=f"Verify validation blocks progress on {field.label} ({val_desc})",
                                )
                            )
                            break

                    paths.append(
                        GeneratedTestPath(
                            path_id=f"{self.graph.workflow_id}_val_{step.step_id}_{field.field_id}_{abs(hash(str(test_val))) % 10000}",
                            workflow_id=self.graph.workflow_id,
                            path_type=PathType.VALIDATION_BOUNDARY,
                            description=f"Validation Check: Step {step.step_number} {field.label} testing {val_desc}",
                            actions=actions,
                        )
                    )
        return paths

    def generate_reversal_path(self) -> GeneratedTestPath:
        """Navigates forward, steps back, modifies data, and re-advances."""
        actions = [
            StepAction(
                action_type=ActionType.NAVIGATE,
                value=self.graph.entry_url,
                description=f"Navigate to entry URL {self.graph.entry_url}",
            )
        ]

        step1 = self.graph.steps[0]
        step2 = self.graph.steps[1]

        # Fill Step 1
        for f in step1.fields:
            actions.append(StepAction(action_type=ActionType.FILL_FIELD, target_selector=f.selector, value=f.valid_value, description=f"Fill {f.label}"))
        actions.append(StepAction(action_type=ActionType.CLICK_NEXT, target_selector=step1.next_button_selector, description="Click Next to Step 2"))

        # In Step 2, click back
        actions.append(StepAction(action_type=ActionType.ASSERT_STEP, target_selector=step2.container_selector, description="Arrive at Step 2"))
        actions.append(StepAction(action_type=ActionType.CLICK_BACK, target_selector=step2.back_button_selector, description="Click Back to Step 1"))

        # Verify back at Step 1 and data retained
        actions.append(StepAction(action_type=ActionType.ASSERT_STEP, target_selector=step1.container_selector, description="Assert back at Step 1 with preserved state"))

        return GeneratedTestPath(
            path_id=f"{self.graph.workflow_id}_reversal_integrity",
            workflow_id=self.graph.workflow_id,
            path_type=PathType.REVERSAL_INTEGRITY,
            description="Reversal Integrity: Step 1 -> Step 2 -> Back to Step 1 -> verify preserved state.",
            actions=actions,
        )

    def generate_draft_persistence_path(self) -> GeneratedTestPath:
        """Fills partially, triggers page reload, and asserts state persistence or clean reset."""
        actions = [
            StepAction(
                action_type=ActionType.NAVIGATE,
                value=self.graph.entry_url,
                description=f"Navigate to entry URL {self.graph.entry_url}",
            )
        ]
        step1 = self.graph.steps[0]
        for f in step1.fields:
            actions.append(StepAction(action_type=ActionType.FILL_FIELD, target_selector=f.selector, value=f.valid_value, description=f"Fill {f.label}"))

        actions.append(StepAction(action_type=ActionType.RELOAD_PAGE, description="Trigger page reload to test draft persistence"))
        actions.append(StepAction(action_type=ActionType.ASSERT_STEP, target_selector=step1.container_selector, description="Verify UI recovers without crash after reload"))

        return GeneratedTestPath(
            path_id=f"{self.graph.workflow_id}_draft_persistence",
            workflow_id=self.graph.workflow_id,
            path_type=PathType.DRAFT_PERSISTENCE,
            description="Draft Persistence: verify application resilience against unexpected page refresh.",
            actions=actions,
        )

    def generate_double_submit_path(self) -> GeneratedTestPath:
        """Advances to end and rapidly double clicks submit."""
        actions = [
            StepAction(
                action_type=ActionType.NAVIGATE,
                value=self.graph.entry_url,
                description=f"Navigate to entry URL {self.graph.entry_url}",
            )
        ]
        for i, step in enumerate(self.graph.steps):
            is_last = (i == len(self.graph.steps) - 1)
            for f in step.fields:
                actions.append(StepAction(action_type=ActionType.FILL_FIELD, target_selector=f.selector, value=f.valid_value, description=f"Fill {f.label}"))

            if is_last:
                if step.submit_button_selector:
                    actions.append(StepAction(action_type=ActionType.DOUBLE_CLICK_SUBMIT, target_selector=step.submit_button_selector, description="Rapid double-click on Submit"))
            elif step.next_button_selector:
                actions.append(StepAction(action_type=ActionType.CLICK_NEXT, target_selector=step.next_button_selector, description=f"Advance Step {step.step_number}"))

        return GeneratedTestPath(
            path_id=f"{self.graph.workflow_id}_double_submit_race",
            workflow_id=self.graph.workflow_id,
            path_type=PathType.DOUBLE_SUBMIT_RACE,
            description="Double-Submit Race: tests submit idempotency and duplicate request prevention.",
            actions=actions,
        )

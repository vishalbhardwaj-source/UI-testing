"""Intake adapter for offtest evidence and declarative workflow specifications."""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from uitest_engine.graph.models import WorkflowGraph, WizardStep, FormField, InputType


class WorkflowIntakeAdapter:
    """Parses offtest evidence.json or standalone workflow definitions into executable WorkflowGraphs."""

    @classmethod
    def from_json_file(cls, path: Path) -> WorkflowGraph:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return WorkflowGraph(**data)

    @classmethod
    def from_offtest_evidence(cls, evidence_path: Path) -> List[WorkflowGraph]:
        """Translates offtest routes and features into preliminary WorkflowGraphs."""
        with open(evidence_path, "r", encoding="utf-8") as f:
            evidence = json.load(f)

        graphs = []
        routes = evidence.get("routes", [])
        features = evidence.get("features", [])

        # Build graphs for discovered mutating/workflow endpoints
        for feat in features:
            feat_id = feat.get("feature_id", "FEAT")
            name = feat.get("name", "Discovered Feature")
            mapped_workflow = feat.get("mapped_workflow", "")

            # Create default 1-step or multi-step graph representation
            graph = WorkflowGraph(
                workflow_id=f"wf_{feat_id.lower().replace('-', '_')}",
                name=name,
                description=f"Automated workflow derived from offtest feature {feat_id}: {mapped_workflow}",
                entry_url="/",
                steps=[
                    WizardStep(
                        step_id="step_1",
                        step_number=1,
                        title=name,
                        fields=[
                            FormField(
                                field_id="primary_input",
                                label="Primary Input",
                                selector="input, textarea, select",
                                input_type=InputType.TEXT,
                                required=True,
                                valid_value="test_data",
                                invalid_values=[""],
                            )
                        ],
                        submit_button_selector="button[type='submit'], button:has-text('Run'), button:has-text('Submit')",
                    )
                ]
            )
            graphs.append(graph)

        return graphs

    @classmethod
    def create_sample_multistep_wizard(cls, base_url: str = "http://localhost:3000") -> WorkflowGraph:
        """Creates a reference 3-step SaaS wizard graph (e.g. Configuration -> Parameters -> Execution)."""
        return WorkflowGraph(
            workflow_id="saas_config_wizard",
            name="SaaS Resource & Configuration Wizard",
            description="3-step form with validation boundaries, state reversal, and submission verification.",
            entry_url="/wizard",
            steps=[
                WizardStep(
                    step_id="step_general",
                    step_number=1,
                    title="General Information",
                    container_selector="[data-testid='step-general'], h2:has-text('General Information')",
                    next_button_selector="button:has-text('Next')",
                    fields=[
                        FormField(
                            field_id="resource_name",
                            label="Resource Name",
                            selector="input[name='resourceName'], input#resourceName, input[placeholder*='name' i]",
                            input_type=InputType.TEXT,
                            required=True,
                            valid_value="Production Pipeline Alpha",
                            invalid_values=["", "  "],
                            boundary_values=["A", "X" * 128],
                        ),
                        FormField(
                            field_id="environment_type",
                            label="Environment Type",
                            selector="select[name='envType'], select#envType",
                            input_type=InputType.SELECT,
                            required=True,
                            valid_value="staging",
                            invalid_values=[""],
                        ),
                    ],
                ),
                WizardStep(
                    step_id="step_config",
                    step_number=2,
                    title="Configuration Parameters",
                    container_selector="[data-testid='step-config'], h2:has-text('Configuration')",
                    back_button_selector="button:has-text('Back')",
                    next_button_selector="button:has-text('Next')",
                    fields=[
                        FormField(
                            field_id="threshold_limit",
                            label="Threshold Limit",
                            selector="input[name='threshold'], input[type='number']",
                            input_type=InputType.NUMBER,
                            required=True,
                            valid_value="50",
                            invalid_values=["", "-10"],
                            boundary_values=["0", "100"],
                        ),
                        FormField(
                            field_id="auto_reconcile",
                            label="Auto Reconcile",
                            selector="input[type='checkbox'][name='autoReconcile']",
                            input_type=InputType.CHECKBOX,
                            required=False,
                            valid_value=True,
                        ),
                    ],
                ),
                WizardStep(
                    step_id="step_review",
                    step_number=3,
                    title="Review & Confirm",
                    container_selector="[data-testid='step-review'], h2:has-text('Review')",
                    back_button_selector="button:has-text('Back')",
                    submit_button_selector="button:has-text('Confirm'), button:has-text('Submit'), button[type='submit']",
                    fields=[],
                ),
            ],
            completion_selector="[data-testid='wizard-success'], :has-text('Success')",
        )

    @classmethod
    def create_url_smoke_workflow(cls, target_url: str) -> WorkflowGraph:
        """Creates a universal health & DOM smoke verification graph for any live URL."""
        from urllib.parse import urlparse
        parsed = urlparse(target_url)
        host = parsed.netloc or "target"

        return WorkflowGraph(
            workflow_id=f"smoke_{host.replace(':', '_').replace('.', '_')}",
            name=f"Smoke & Security Verification: {target_url}",
            description=f"Automated DOM health, responsiveness, error logging, and air-gap egress verification for {target_url}.",
            entry_url=target_url,
            steps=[
                WizardStep(
                    step_id="page_load_and_branding",
                    step_number=1,
                    title="Page Load & DOM Integrity",
                    container_selector="body",
                    fields=[],
                    next_button_selector=None,
                    submit_button_selector=None,
                )
            ],
            completion_selector="body",
        )

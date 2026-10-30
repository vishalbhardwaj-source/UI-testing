"""Self-tests for the path synthesis and state machine generator."""

from uitest_engine.graph.path_generator import PathGenerator
from uitest_engine.parser.offtest_adapter import WorkflowIntakeAdapter
from uitest_engine.graph.models import PathType


def test_path_generator_synthesizes_all_suites():
    graph = WorkflowIntakeAdapter.create_sample_multistep_wizard()
    generator = PathGenerator(graph)
    paths = generator.generate_all_paths()

    # Verify all 5 path types are present
    path_types = {p.path_type for p in paths}
    assert PathType.HAPPY_PATH in path_types
    assert PathType.VALIDATION_BOUNDARY in path_types
    assert PathType.REVERSAL_INTEGRITY in path_types
    assert PathType.DRAFT_PERSISTENCE in path_types
    assert PathType.DOUBLE_SUBMIT_RACE in path_types

    # Happy path must have step actions
    happy_path = next(p for p in paths if p.path_type == PathType.HAPPY_PATH)
    assert len(happy_path.actions) >= len(graph.steps)


def test_path_generator_validation_boundaries():
    graph = WorkflowIntakeAdapter.create_sample_multistep_wizard()
    generator = PathGenerator(graph)
    validation_paths = generator.generate_validation_boundary_paths()

    # Form has fields with invalid and boundary values, so multiple validation paths must be produced
    assert len(validation_paths) > 0
    for vp in validation_paths:
        assert vp.path_type == PathType.VALIDATION_BOUNDARY
        # Last action of a validation boundary test must be ASSERT_ERROR
        assert vp.actions[-1].action_type.value == "assert_error"

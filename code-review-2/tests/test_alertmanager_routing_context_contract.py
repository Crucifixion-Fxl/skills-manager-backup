"""Consumer negotiation and scope; the central reader owns admission."""
import json
import re
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
REFS = SKILL / 'references'
GUIDE = REFS / 'alertmanager-routing-context.md'
PATH = 'clusters/tencent-100014919455-cn-main/victoria-metrics-config/pagerduty.yaml'


def test_descriptor_is_independent_and_fixed():
    assert json.loads((REFS / 'alertmanager-routing-context-contract.json').read_text()) == {
        'schema_version': 1,
        'capability': 'alertmanager-routing-context/v1',
        'tool': 'read_review_source',
        'operation': 'alertmanager-routing',
        'flag': 'CODE_REVIEW_ALERTMANAGER_ROUTING_CONTEXT_ENABLED',
    }


def test_documented_request_is_exact_and_fixed():
    examples = re.findall(r'```json\n(.*?)\n```', GUIDE.read_text(), re.S)
    assert len(examples) == 1
    assert json.loads(examples[0]) == {
        'operation': 'alertmanager-routing', 'source': 'root',
        'revision': 'head', 'path': PATH,
    }
    text = GUIDE.read_text()
    for required in ('project_id=419', 'revision=base|head', 'meta.files',
                     '固定 base/head', '当前变更列表', '默认设为 false', 'UNSUPPORTED_FILE'):
        assert required in text


def test_output_and_refusal_boundaries_are_explicit():
    text = GUIDE.read_text()
    for required in ('coverage=declarations_only', 'effective_configuration_resolved=false',
                     'blob_sha', '按源码顺序完整', 'group_by=null', 'routing_key_ref',
                     'omitted_fields=["external_secret_spec","route_timing","notification_templates"]',
                     'ExternalSecret', '不输出', '不代表它的 spec', '未知 matcher',
                     '嵌套路由须拒绝', '模板字符串不返回', 'UNKNOWN', '不是 ABSENT',
                     'absent/ABSENT_IN_FIXED_TREE', '保持 `incomplete`',
                     '不得将完整投影写入普通 artifacts', '不改用 Git、shell、API',
                     '不渲染 overlay', '不调用集群'):
        assert required in text, required


def test_consumer_entry_points_link_to_shipped_contract():
    for name in ('step-0-intake.md', 'ci-integration.md', 'a4x-deployment-review-routing.md'):
        content = (REFS / name).read_text()
        assert '(alertmanager-routing-context.md)' in content

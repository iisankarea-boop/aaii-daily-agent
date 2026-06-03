import unittest

from scripts.zixun.models import SourceItem, dedupe_items


class ModelTests(unittest.TestCase):
    def test_source_item_generates_stable_link_id(self):
        item = SourceItem(
            source="github",
            type="repository",
            title="owner/repo",
            url="https://github.com/owner/repo",
            summary="Useful agent framework",
            topics=["ai_agent"],
            metadata={"stars": 10},
        )

        self.assertEqual(item.id, "github:https://github.com/owner/repo")
        self.assertEqual(item.to_dict()["metadata"]["stars"], 10)

    def test_dedupe_keeps_first_item_for_same_url(self):
        first = SourceItem("github", "repository", "A", "https://x.test/a", "", [], {})
        second = SourceItem("hublens", "repository", "A copy", "https://x.test/a", "", [], {})

        result = dedupe_items([first, second])

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].source, "github")

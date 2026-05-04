from backend.app.services.extractors.memory_extractor import MemoryExtractor


class StubModelExtractionClient:
    def extract_facts(self, events, *, subject_name=None):
        return [
            {
                "subject": subject_name,
                "predicate": "likes",
                "object": "爵士乐",
                "confidence": 0.86,
                "excerpt": events[0]["content_text"],
                "happened_at": events[0]["happened_at"],
                "source_name": "model-source.txt",
            }
        ]


def test_memory_extractor_detects_general_preference_phrases() -> None:
    extractor = MemoryExtractor()
    facts = extractor.extract_facts(
        [
            {
                "speaker": "她",
                "content_text": "我最喜欢海边，也不喜欢下雨。",
                "happened_at": "2026-04-20",
                "metadata": {"raw": {"source_name": "chat.txt"}},
            }
        ]
    )

    assert [
        (fact["predicate"], fact["object"])
        for fact in facts
    ] == [
        ("likes", "海边"),
        ("dislikes", "下雨"),
    ]


def test_memory_extractor_resolves_second_person_habit_to_subject() -> None:
    extractor = MemoryExtractor()
    facts = extractor.extract_facts(
        [
            {
                "speaker": "我",
                "content_text": "我记得你也会把旧照片收好。",
                "happened_at": "2026-04-20",
                "metadata": {"raw": {"source_name": "chat.txt"}},
            }
        ],
        subject_name="她",
    )

    assert [
        (fact["subject"], fact["predicate"], fact["object"])
        for fact in facts
    ] == [
        ("她", "habit", "把旧照片收好"),
    ]


def test_memory_extractor_accepts_model_extracted_facts() -> None:
    extractor = MemoryExtractor(model_client=StubModelExtractionClient())
    facts = extractor.extract_facts(
        [
            {
                "speaker": "我",
                "content_text": "她听歌的时候会安静很久。",
                "happened_at": "2026-04-20",
                "metadata": {"raw": {"source_name": "chat.txt"}},
            }
        ],
        subject_name="她",
    )

    assert any(
        fact["predicate"] == "likes" and fact["object"] == "爵士乐"
        for fact in facts
    )

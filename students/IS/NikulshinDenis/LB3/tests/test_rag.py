from logic.rag import unique_chunks


def test_unique_chunks():
    chunks = [
        {
            "filename": "test.docx",
            "chunk_index": 0,
            "similarity": 0.8
        },
        {
            "filename": "test.docx",
            "chunk_index": 0,
            "similarity": 0.9
        }
    ]

    result = unique_chunks(chunks)

    assert len(result) == 1
    assert result[0]["similarity"] == 0.9


def test_different_chunks():
    chunks = [
        {
            "filename": "test.docx",
            "chunk_index": 0,
            "similarity": 0.8
        },
        {
            "filename": "test.docx",
            "chunk_index": 1,
            "similarity": 0.9
        }
    ]

    assert len(unique_chunks(chunks)) == 2


def test_different_documents():
    chunks = [
        {
            "filename": "first.docx",
            "chunk_index": 0,
            "similarity": 0.8
        },
        {
            "filename": "second.docx",
            "chunk_index": 0,
            "similarity": 0.9
        }
    ]

    assert len(unique_chunks(chunks)) == 2


def test_empty_chunks():
    assert unique_chunks([]) == []
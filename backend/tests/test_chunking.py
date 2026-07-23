from app.services.rag.chunking import chunk_text


def test_empty_text_returns_no_chunks():
    assert chunk_text("") == []
    assert chunk_text("   \n\n  ") == []


def test_short_text_is_a_single_chunk():
    text = "Paragraph one.\n\nParagraph two."
    chunks = chunk_text(text, max_tokens=500, overlap_tokens=50)
    assert len(chunks) == 1
    assert "Paragraph one." in chunks[0].text
    assert "Paragraph two." in chunks[0].text


def test_long_text_splits_into_multiple_chunks_with_overlap():
    paragraphs = [f"This is paragraph number {i} with some extra padding words." for i in range(60)]
    text = "\n\n".join(paragraphs)

    chunks = chunk_text(text, max_tokens=50, overlap_tokens=10)

    assert len(chunks) > 1
    # every chunk should respect roughly the token budget
    for c in chunks:
        assert c.approx_tokens <= 60  # allow slack: last paragraph pushing over budget
    # overlap: the tail of one chunk should reappear at the head of the next
    assert chunks[0].text.split("\n\n")[-1] in chunks[1].text


def test_chunk_indices_are_sequential():
    text = "\n\n".join(f"Para {i}" for i in range(3))
    chunks = chunk_text(text, max_tokens=1, overlap_tokens=0)
    assert [c.index for c in chunks] == list(range(len(chunks)))

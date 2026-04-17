from paddleocr import PaddleOCR

ocr_engine = PaddleOCR(
    use_textline_orientation=True,
    lang="en"
)


def _extract_items_from_result(result):
    """
    Extract (x_min, y_min, text) triples from a PaddleOCR result page.

    Supports:
    - PaddleOCR v3  : result page is a dict-like OCRResult with 'dt_boxes' + 'rec_texts'
    - Legacy format : result page is a list of [bbox, (text, confidence)] pairs
    """
    if not isinstance(result, list) or not result:
        return []

    first_page = result[0]
    items = []  # (x_min, y_min, text)

    # ── PaddleOCR v3 (dict-like OCRResult) ──────────────────────────────────
    if hasattr(first_page, "get"):
        rec_texts = first_page.get("rec_texts")
        if rec_texts is None:
            rec_texts = []

        # dt_boxes / rec_boxes may be numpy arrays – avoid `or` truth-test on them
        dt_boxes = first_page.get("dt_boxes")
        if dt_boxes is None:
            dt_boxes = first_page.get("rec_boxes")

        # Safely determine whether we have usable bounding boxes
        has_boxes = dt_boxes is not None and len(dt_boxes) == len(rec_texts) and len(rec_texts) > 0

        if has_boxes:
            for box, text in zip(dt_boxes, rec_texts):
                text = str(text).strip()
                if not text:
                    continue
                try:
                    import numpy as np
                    box = np.array(box)
                    # Shape (4, 2): four corner points each with [x, y]
                    if box.ndim == 2 and box.shape[1] == 2:
                        xs = box[:, 0].tolist()
                        ys = box[:, 1].tolist()
                    # Shape (8,): flat [x1,y1,x2,y2,x3,y3,x4,y4]
                    elif box.ndim == 1 and len(box) == 8:
                        xs = box[0::2].tolist()
                        ys = box[1::2].tolist()
                    # Unknown – skip bbox, use index as pseudo-Y
                    else:
                        items.append((0, len(items) * 20, text))
                        continue
                    items.append((min(xs), min(ys), text))
                except Exception:
                    items.append((0, len(items) * 20, text))
        else:
            # Bounding boxes unavailable – fall back to sequential pseudo-positions
            for i, text in enumerate(rec_texts):
                text = str(text).strip()
                if text:
                    items.append((0, i * 20, text))

        return items

    # ── Legacy PaddleOCR (list of [bbox, (text, confidence)]) ───────────────
    if isinstance(first_page, list):
        for line in first_page:
            if (
                isinstance(line, (list, tuple))
                and len(line) > 1
                and isinstance(line[1], (list, tuple))
                and len(line[1]) > 0
            ):
                bbox = line[0]
                text = str(line[1][0]).strip()
                if not text:
                    continue
                xs = [pt[0] for pt in bbox]
                ys = [pt[1] for pt in bbox]
                items.append((min(xs), min(ys), text))

    return items


def _group_into_rows(items, y_threshold=18):
    """
    Group items into rows by Y-axis proximity.

    Items whose Y positions are within `y_threshold` pixels of the current
    row's running-average Y are merged into the same row.  Within each row
    items are sorted left-to-right by X so column order is preserved.
    """
    if not items:
        return []

    sorted_items = sorted(items, key=lambda it: it[1])  # top-to-bottom

    rows = []
    current_row = [sorted_items[0]]
    current_y = float(sorted_items[0][1])

    for item in sorted_items[1:]:
        if abs(item[1] - current_y) <= y_threshold:
            current_row.append(item)
            # Keep the running average so skewed rows stay together
            current_y = sum(it[1] for it in current_row) / len(current_row)
        else:
            rows.append(sorted(current_row, key=lambda it: it[0]))
            current_row = [item]
            current_y = float(item[1])

    if current_row:
        rows.append(sorted(current_row, key=lambda it: it[0]))

    return rows


def _rows_to_text(rows):
    """
    Render row-grouped items as human-readable, column-separated text.

    Columns within the same row are joined with '  |  ' so the LLM can
    recognise table structure (e.g. "Web Design  |  2  |  200.00  |  400.00").
    """
    lines = []
    for row in rows:
        texts = [item[2] for item in row]
        lines.append("  |  ".join(texts))
    return "\n".join(lines)


def extract_text_from_images(image_paths):
    """
    Run PaddleOCR on each image and return a single structured string.

    Tables are reconstructed from bounding-box coordinates so that each
    logical row in the invoice becomes one line with columns separated by
    '  |  '.  Multiple pages are separated by a page-break marker.
    """
    all_pages = []

    for img_path in image_paths:
        result = ocr_engine.ocr(img_path)
        items = _extract_items_from_result(result)
        rows = _group_into_rows(items)
        page_text = _rows_to_text(rows)
        if page_text:
            all_pages.append(page_text)

    return "\n\n--- PAGE BREAK ---\n\n".join(all_pages)
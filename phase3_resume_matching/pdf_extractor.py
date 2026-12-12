def extract_ordered_text(doc):

    all_pages_text = []

    for page in doc:

        blocks = page.get_text("dict")["blocks"]

        text_blocks = []

        # استخراج بلوک‌های متنی و مختصات آن‌ها
        for block in blocks:

            if "lines" not in block:
                continue

            x0, y0, x1, y1 = block["bbox"]

            block_text = " ".join(
                span["text"]
                for line in block["lines"]
                for span in line["spans"]
            ).strip()

            if block_text:
                text_blocks.append({
                    "x0": x0,
                    "x1": x1,
                    "y": y0,
                    "text": block_text
                })

        # تشخیص وجود دو ستون
        sorted_blocks = sorted(
            text_blocks,
            key=lambda block: block["x0"]
        )

        candidates = []

        page_width = page.rect.width

        for i in range(len(sorted_blocks) - 1):

            left_group = sorted_blocks[:i + 1]
            right_group = sorted_blocks[i + 1:]

            left_max_x1 = max(
                block["x1"] for block in left_group
            )

            right_min_x0 = min(
                block["x0"] for block in right_group
            )

            gap = right_min_x0 - left_max_x1

            if (
                gap > 0
                and right_min_x0 > page_width * 0.70
                and left_max_x1 < page_width * 0.75
            ):
                candidates.append({
                    "gap": gap,
                    "boundary": (left_max_x1 + right_min_x0) / 2
                })

        # اگر دو ستون وجود داشته باشد
        if candidates:

            best_candidate = max(
                candidates,
                key=lambda item: item["gap"]
            )

            column_boundary = best_candidate["boundary"]

            right_column = [
                block for block in text_blocks
                if block["x0"] > column_boundary
            ]

            left_column = [
                block for block in text_blocks
                if block["x0"] < column_boundary
            ]

            right_text = "\n".join(
                block["text"] for block in right_column
            )

            left_column.sort(
                key=lambda block: block["y"]
            )

            left_text = "\n".join(
                block["text"] for block in left_column
            )

            page_text = right_text + "\n" + left_text

        else:

            # اگر صفحه فقط یک ستون داشته باشد
            text_blocks.sort(
                key=lambda block: block["y"]
            )

            page_text = "\n".join(
                block["text"] for block in text_blocks
            )

        all_pages_text.append(page_text)

    return "\n".join(all_pages_text)
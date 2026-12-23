import unittest

from meitei_ocr_layout import group_word_boxes


def region(left, top, right, bottom, name):
    return {"box": (left, top, right, bottom), "name": name}


class OCRReadingOrderTests(unittest.TestCase):
    def test_groups_words_with_variable_box_heights_into_visual_lines(self):
        boxes = [
            region(120, 12, 180, 38, "second"),
            region(10, 10, 90, 30, "first"),
            region(12, 55, 80, 80, "next-line"),
            region(95, 14, 115, 36, "middle"),
        ]
        lines = group_word_boxes(boxes)
        self.assertEqual([[item["name"] for item in line] for line in lines],
                         [["first", "middle", "second"], ["next-line"]])

    def test_orders_lines_top_to_bottom_and_words_left_to_right(self):
        boxes = [
            region(200, 80, 250, 105, "lower-right"),
            region(20, 10, 70, 30, "upper-left"),
            region(100, 10, 150, 30, "upper-right"),
            region(20, 80, 80, 105, "lower-left"),
        ]
        lines = group_word_boxes(boxes)
        self.assertEqual([[item["name"] for item in line] for line in lines],
                         [["upper-left", "upper-right"],
                          ["lower-left", "lower-right"]])

    def test_empty_detection_returns_no_lines(self):
        self.assertEqual(group_word_boxes([]), [])


if __name__ == "__main__":
    unittest.main()

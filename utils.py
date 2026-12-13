
import arabic_reshaper
from bidi.algorithm import get_display
import logging


def format_persian(text):
    reshaped_text = arabic_reshaper.reshape(str(text))
    return get_display(reshaped_text)


def setup_logging(gui_handler=None):

    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)

    # جلوگیری از ثبت چندباره Handlerها
    for handler in logger.handlers[:]:
        if getattr(handler, "is_jobvision_handler", False):
            logger.removeHandler(handler)
            handler.close()

    # نمایش لاگ در ترمینال
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(
        logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    )
    console_handler.is_jobvision_handler = True
    logger.addHandler(console_handler)

    # ارسال لاگ به رابط گرافیکی
    if gui_handler:
        gui_handler.is_jobvision_handler = True
        logger.addHandler(gui_handler)

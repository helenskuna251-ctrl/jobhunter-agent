import base64
from llm import vision_completion

EXTRACT_PROMPT = """请提取图片中的所有文字内容。
要求：
1. 保持原始排版和换行
2. 不要添加任何解释、总结或额外内容
3. 只输出图片中的原始文字"""


def extract_text_from_image(uploaded_file) -> str:
    """从上传的图片中提取文字，接收 Streamlit UploadedFile 对象"""
    image_bytes = uploaded_file.read()
    image_base64 = base64.b64encode(image_bytes).decode("utf-8")
    return vision_completion(image_base64, EXTRACT_PROMPT)
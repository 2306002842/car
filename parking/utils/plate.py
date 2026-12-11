"""车牌识别封装 —— hyperlpr3（ONNX，CPU 推理）

对外唯一入口: recognize(image_path) -> dict
识别失败时绝不抛异常，返回 {plate: '', confidence: 0, elapsed: ms}

hyperlpr3 0.1.3 API 说明:
  catcher = hyperlpr3.LicensePlateCatcher()
  results = catcher(bgr_ndarray)   # 入参必须是 numpy 数组，不能是文件路径
  每条结果格式: [plate_code, rec_confidence, plate_type, bbox_list]
"""
import os
import time
import re

import numpy as np

# hyperlpr3 延迟导入（避免 settings 未配置时 import 报错）
_ENGINE = None
_ENGINE_ERROR = None

# 中国车牌：省份+字母+5~7位（含新能源8位、挂/学/警港澳尾字）
PLATE_RE = re.compile(
    r'^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领]'
    r'[A-Z][A-Z0-9]{4,6}[A-Z0-9挂学警港澳]?$'
)


def _get_engine():
    """懒加载识别引擎（首次调用时初始化 ONNX 模型）"""
    global _ENGINE, _ENGINE_ERROR
    if _ENGINE is None and _ENGINE_ERROR is None:
        try:
            import hyperlpr3
            try:
                # 720p 摄像头画面用 640 高精度检测更稳
                from hyperlpr3.common.typedef import DETECT_LEVEL_HIGH
                _ENGINE = hyperlpr3.LicensePlateCatcher(detect_level=DETECT_LEVEL_HIGH)
            except Exception:
                _ENGINE = hyperlpr3.LicensePlateCatcher()
        except Exception as e:
            _ENGINE_ERROR = str(e)
            _ENGINE = None
    return _ENGINE


def is_valid_plate(plate: str) -> bool:
    """判断车牌号是否符合中国车牌格式"""
    if not plate:
        return False
    return bool(PLATE_RE.match(plate.upper().replace(' ', '')))


def normalize_plate(plate: str) -> str:
    """清洗车牌: 去空格、去分隔点、全角转半角、统一大写"""
    if not plate:
        return ''
    plate = plate.replace('·', '').replace('•', '').replace('点', '')
    return re.sub(r'\s+', '', plate).upper().strip()


def _read_image(image_path: str):
    """读取图片为 BGR ndarray（兼容中文路径）"""
    import cv2
    try:
        # cv2.imread 在 Windows 中文路径下会失败，用 imdecode 兜底
        data = np.fromfile(image_path, dtype=np.uint8)
        img = cv2.imdecode(data, cv2.IMREAD_COLOR)
        return img
    except Exception:
        return None


def _pick_best(results):
    """从识别结果列表取首条: [plate_code, confidence, plate_type, bbox]"""
    if not results:
        return None
    best = None
    for item in results:
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            code = normalize_plate(str(item[0]))
            conf = float(item[1])
            if not code:
                continue
            if best is None or conf > best['confidence']:
                bbox = item[3] if len(item) > 3 else None
                best = {'plate': code, 'confidence': round(conf, 4), 'bbox': bbox}
    return best


def _rotate(img, angle):
    """旋转图片（90/180/270），用于倒转车牌的兜底识别"""
    import cv2
    if angle == 90:
        return cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
    if angle == 180:
        return cv2.rotate(img, cv2.ROTATE_180)
    if angle == 270:
        return cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
    return img


def recognize(image_path: str) -> dict:
    """
    识别车牌

    :param image_path: 图片文件绝对路径
    :return: {'plate': '京A12345', 'confidence': 0.95, 'elapsed': 123,
              'ok': bool, 'rotated': int|None, 'boxes': [...]}
    """
    result = {
        'plate': '',
        'confidence': 0.0,
        'elapsed': 0,
        'boxes': [],
        'ok': False,
        'rotated': None,
    }
    if not os.path.exists(image_path):
        result['error'] = '文件不存在'
        return result

    start = time.time()
    engine = _get_engine()
    if engine is None:
        result['error'] = f'hyperlpr3 未就绪: {_ENGINE_ERROR}'
        result['elapsed'] = int((time.time() - start) * 1000)
        return result

    img = _read_image(image_path)
    if img is None or img.size == 0:
        result['error'] = '图片读取失败'
        result['elapsed'] = int((time.time() - start) * 1000)
        return result

    try:
        # 先原图识别；失败则依次尝试旋转 90/270/180 度（应对手机竖拍）
        for angle in (None, 90, 270, 180):
            frame = img if angle is None else _rotate(img, angle)
            try:
                raw = engine(frame)
            except Exception:
                continue
            best = _pick_best(raw)
            if best:
                result['plate'] = best['plate']
                result['confidence'] = best['confidence']
                result['boxes'] = best['bbox'] or []
                result['rotated'] = angle
                result['ok'] = is_valid_plate(best['plate'])
                break
    except Exception as e:
        result['error'] = str(e)
    finally:
        result['elapsed'] = int((time.time() - start) * 1000)

    return result

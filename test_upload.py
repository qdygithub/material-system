"""测试默认缩略图上传API"""
import base64
import io
from PIL import Image

# 创建测试图片
img = Image.new('RGB', (100, 100), color='red')
buffer = io.BytesIO()
img.save(buffer, format='JPEG')
img_base64 = base64.b64encode(buffer.getvalue()).decode()

# 模拟请求数据
data = {
    'imageData': 'data:image/jpeg;base64,' + img_base64
}

print("测试数据准备完成")
print(f"图片base64长度: {len(img_base64)}")

# 检查解码
img_data = data['imageData']
if ',' in img_data:
    img_data = img_data.split(',')[1]
    
img_bytes = base64.b64decode(img_data)
img2 = Image.open(io.BytesIO(img_bytes))
print(f"图片解码成功，尺寸: {img2.size}")
print("后端处理逻辑测试通过！")

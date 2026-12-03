# 경주에 대한 여행 포스터를 생성하시오.
# 파일 이름은 직접입력
# 사이즈도 직접입력

import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI,OpenAIError
import base64
import binascii
from io import BytesIO
from PIL import Image,UnidentifiedImageError

# 파일 저장위치
OUTPUT_DIR = Path(__file__).resolve().parent/'outputs'
load_dotenv()
api_key = os.getenv('open_ai_key')

#client 생성
client = OpenAI(api_key=api_key)

# 모델 속성설정
model = 'gpt-image-2'
image_size = '1024x1024'
EXPECTED_SIZE =(1024,1024)                         # 생성된 이미지 사이즈 확인
image_quality ='medium'
base_image_path = OUTPUT_DIR/'travelposter.png'

poster_prompt = '''
경주 여행 홍보 포스터에 사용할 글자가 없는 배경 일러스트.
노을이 지는 하늘 아래 불국사와 다보탑, 첨성대, 동궁과 월지의 야경,
대릉원의 둥근 고분과 벚꽃길이 조화롭게 배치되어 있다.
따뜻한 주황색과 분홍색, 은은한 남색 톤으로 고즈넉하고 아름다운 분위기를 표현한다.
깔끔한 평면 벡터와 부드러운 3차원 질감을 결합하고,
위쪽에는 나중에 제목을 넣을 넓고 깨끗한 여백을 남긴다.
글자, 숫자, 로고, 워터마크, 사람 얼굴은 넣지 않는다.
'''.strip()

# png파일 변환
def decode_png(image_base64:str|None,expected_size:tuple[int,int]) -> bytes:
    if not image_base64:
        raise ValueError('이미지가 없습니다. 확인하시기 바랍니다.')
    try:
        image_bytes =base64.b64decode(image_base64, validate= True)
    except Exception as e :
        print(f'에러코드 :{e}')

    try:
        with Image.open(BytesIO(image_bytes)) as image:
            image.load()
            if image.fotmat != 'PNG':
                raise ValueError('반환된 이미지가 PNG 형식이 아닙니다.')
            if image.size != expected_size:
                raise ValueError(f'반환 이미지 크기가 다릅니다. :{image.size}')
    except Exception as e:
        print(f'에러코드 :{e}')

    return image_bytes

# 이미지 생성 요청을 모델에게 전달
def generate_poster():
    started_at = time.perf_counter()
    result = client.images.generate(
        model =model,
        prompt = poster_prompt,
        size= image_size,
        quality=image_quality,
        output_format='png',
    )

    image_item = result.data[0] if result.data else None
    image_base64 = getattr(image_item,'b64_json', None)
    image_bytes = decode_png(image_base64,EXPECTED_SIZE)

    # 파일저장
    OUTPUT_DIR.mkdir(parents=True,exist_ok=True)
    base_image_path.write_bytes(image_bytes)
    finished_at = time.perf_counter() - started_at

    print(f'생성파일 :{base_image_path.resolve()}')
    print(f'이미지 크기 :{image_size}')
    print(f'생성 품질 :{image_quality}')
    print(f'소요시간 :{finished_at}')

# 실행
def main() -> None:
    try:
        generate_poster()
    except Exception as e:
        print(f'에러코드 {e}')

#main함수 실행
if __name__ =='__main__':
    main()
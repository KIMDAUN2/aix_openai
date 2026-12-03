# 경주여행 사진을 입력받아
# ---- 이미지 분석해서 
# 경주여행 포스터를 생성하시오.

import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI

import base64
import binascii
from urllib.parse import urlparse
from io import BytesIO  
from PIL import Image,UnidentifiedImageError 

# 파일 경로, 키 불러오기
LAB_DIR =Path(__file__).resolve().parent
OUTPUT_DIR = Path(__file__).resolve().parent/'outputs'

# 입력받은 사진
INPUT_IMAGE_PATH = LAB_DIR /'travelposter2.jpg'


load_dotenv()
api_key = os.getenv('open_ai_key')

# client 생성
client = OpenAI(api_key=api_key)

# 모델 속성설정
model2 = 'gpt-image-2'
image_size = '1024x1024'
EXPECTED_SIZE= (1024,1024)
image_quality = 'medium'
base_image_path = OUTPUT_DIR/'travelposter3.png'
poster_prompt ='''
함께 올린 사진을 활용해서
실제 입력 사진을 포스터의 핵심 이미지로 활용해주세요.

[주제]
노을빛에 물든 벚꽃이 화면 전체를 감싸는 봄날의 경주.
벚꽃이 가장 먼저 눈에 들어오는 포인트가 되도록 합니다.

[반드시 들어갈 요소]
첫 번째 이미지에서:
- 계단이 있는 단청 궁궐 건물
- 가운데 석탑
- 둥근 고분 여러 개
- 첨성대
- 연못 위 정자와 물에 비친 반영
- 등불이 놓인 돌길과 길 위에 떨어진 꽃잎
- 소나무와 분홍빛 구름
두 번째 이미지에서:
- 금색 장식이 있는 9층 목탑 (층수, 지붕 모양, 금색 난간과 꼭대기 장식 유지)
- 길 양옆으로 이어진 벚꽃 가로수길

[구도]
변경되어도 상관없고, 너무 겹쳐보이지 않게 합니다.

[스타일]
- 일러스트가 아니여도, 그림체는 통일합니다.
- 경주여행을 하나의 포스터로 완벽하게 보여줍니다.

[제외]
- 불러온 사진의 자동차, 도로 표지판, 전선, 차선, 파란 낮 하늘은 넣지 않습니다.
- 경주라는 타이틀을 예쁜글시체로 같이 보여줍니다.
'''.strip()

# 파일 변환
def decode_png(image_base64:str|None,excepted_size:tuple[int,int]):
    if not image_base64:
        raise ValueError('이미지가 없습니다. 확인하시기 바랍니다.')

    # 이미지 변환
    try:
        image_bytes = base64.b64decode(image_base64, validate=True)
    except Exception as e:
        print(f'에러코드 : {e}')

    # 이미지 학인
    try:
        with Image.open(BytesIO(image_bytes)) as image:
            image.load()
            if image.format != 'PNG':
                raise ValueError('반환된 이미지가 PNG 형식이 아닙니다.')
            if image.size != excepted_size:
                raise ValueError(f'반환 이미지 크기가 다릅니다, :{image.size}')
    except Exception as e :
        print(f'에러코드 {e}')

    return image_bytes

#이미지 생성해달라고 모델 전달/ 이미지 저장한 위치 전달
def generate_poster():
    started_at = time.perf_counter()

    with open(INPUT_IMAGE_PATH,'rb') as image_file:
        result = client.images.edit(
            model=model2,
            image=image_file,
            prompt=poster_prompt,
            size=image_size,
            quality=image_quality,
            output_format='png'
        )

        #result 이미지 코드 분리
        image_item = result.data[0] if result.data else None

        #image_item 에서 base64코드를 분리
        image_base64 = getattr(image_item,'b64_json',None)
        image_bytes = decode_png(image_base64,EXPECTED_SIZE)

        #파일저장
        #폴더생성
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        base_image_path.write_bytes(image_bytes)
        finished_at = time.perf_counter() -started_at

        # 출력화면
        print(f'생성파일 :{base_image_path.resolve()}')
        print(f'이미지크기 : {image_size}')
        print(f'생성 품질 : {image_quality}')
        print(f'소요시간 : {finished_at}')

        return base_image_path

#실행
def main():
    try:
        generate_poster()
    except Exception as e:
        print(f'에러코드 : {e}')

#해당파일에서 바로 실행을 하면 main() 함수를 실행
if __name__== '__main__':
    main()
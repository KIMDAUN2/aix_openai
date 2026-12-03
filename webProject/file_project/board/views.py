from django.shortcuts import render
from django.http import JsonResponse
from dotenv import load_dotenv
from pathlib import Path
import os
from openai import OpenAI

# 전역변수 - .env 파일 불러오기
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
env_file = BASE_DIR/'.env'
load_dotenv(env_file)
api_key = os.getenv('open_ai_key')

# client생성
client = OpenAI(api_key=api_key)
model = 'gpt-5.6'

analysis_prompt = '''
이미지를 다음 형식으로 분석해 주세요.
[관찰 사실]
- 화면에서 직접 확인되는 대상, 색상, 모양, 위치, 상태만 작성합니다.
[가능한 해석]
- 관찰 사실에 근거한 해석만 작성하고 확정적인 표현을 피합니다.
'''.strip()

# json형태로 보냄.
def bopenAi(request):
    # ajax가 POST로 보낸 image값을 꺼냄 (형태는 base64)
    image_source = request.POST.get('image')   
    if not image_source:
        return JsonResponse({'result':'이미지를 첨부해 주세요.'})

    try:
        # open ai api 모델 전달
        response = client.responses.create(
            model = model,
            input = [
                {   # 사용자가 보낸 메세지
                    'role':'user',   
                    'content':[
                        {'type':'input_text','text':analysis_prompt},   # 텍스트 지시문
                        {'type':'input_image','image_url':image_source},
                    ],
                }
            ],
            store = False    #open ai서버에 저장하지 말라는 옵션
        )
        result = response.output_text.strip()   # ai가 쓴 텍스트만 꺼내고 공백 제거
        print('확인 : ',result)

    except Exception as e:
        print(f'에러코드 : {e}')
        result = f'에러코드 : {e}'

    # response - json형태로 전달
    context = {'result':result}   # 결과를 딕셔너리 형태로 만듬
    return JsonResponse(context)  #json으로 바꿔 ajax에 돌려줌,브라우저에서 js로 읽을 수 있음


def blist(request):
    return render(request,'blist.html')
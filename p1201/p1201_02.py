# 멀티턴
# 여행지를 입력하면 경주에 부모님이랑 여행을 할꺼야, 
# 부산에서 출발해서 
# 경주 1박2일 여행코스를 추천
# 2박 3일 여행코스로 변경 해줘

import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI

# 1. 파일불러오기
load_dotenv()
api_key = os.getenv('open_ai_key')
# print(api_key)

# 2. OpenAI 객체생성
client = OpenAI(api_key=api_key)

# instructions : 모델의 역할 지정 (요리 전문가 -> 여행 전문가)
ASSISTANT_INSTRUCTIONS = '''
당신은 여행 전문가입니다. 출발지, 여행지, 함께 가는 사람에 맞는 여행코스를 추천해 주세요.
여행제목, 여행기간, 교통편, 일정, 이동시간, 식사장소, 여행장소 등으로 알려주세요.
부모님과 함께하는 여행이면 걷는 거리가 길지 않고 쉬는 시간이 있는 일정으로 구성해 주세요.
'''

# user_input:입력정보, previous_id : 이전 turn의 id(번호)
def create_turn(user_input, previous_id: str | None):
    # 요청에 필요한 설정은 딕셔너리로 하나에 모아 둠
    request_options: dict = {
        'model': 'gpt-5.6-sol',                  #사용할 모델
        'instructions': ASSISTANT_INSTRUCTIONS,  # 위에서 만든 역할 지시문
        'input': user_input,                     # 사용자 입력
        'max_output_tokens': 1200,               # 답변길이 1200으로 늘림
    }
    # 이전 turn이 존재하면 previous_response_id를 추가 → 앞의 대화를 기억함
    if previous_id is not None:
        request_options['previous_response_id'] = previous_id
    # 스트리밍 요청
    try:
        response = client.responses.create(**request_options, stream=True)
    except Exception as e:
        print(f'에러코드 : {e}')
        raise SystemExit(0)   # 실패하면 response가 없으므로 종료
    return response

# [ 실행 ]
# 3. 첫번째 입력
travel_request = input(
    '여행 요청을 입력하세요 (예: 부모님이랑 부산에서 출발해서 경주 1박2일 여행코스 추천해줘) >> '
)

# 4. 실행
started_time = time.perf_counter()  # 시간생성-시작시간.
first_delta_at = None               # 첫번째 응답이 온 시간을 저장

# 스트리밍방식에서 저장
pieces: list[str] = []
completed_response = None    # 첫번째 최종 응답 저장
completed_response2 = None   # 두번째 최종 응답 저장

first_response = create_turn(travel_request, previous_id=None)  #previous_id =None: 새 대화로 시작

print()
# 스트리밍으로 응답 받기
for event in first_response:
    # delta :글자조간이 도착했다라는 뜻
    if event.type == 'response.output_text.delta':
        if first_delta_at is None:              
            first_delta_at = time.perf_counter()  # 첫번째 응답이 온 시간
        pieces.append(event.delta)                # 부분적인정보를 리스트에 저장
        print(event.delta, end='', flush=True)    # 바로 출력
    # complated: 답변이 끝났다는 뜻
    elif event.type == 'response.completed':
        completed_response = event.response       # 완료정보를 저장
        print()
        print(f'첫번째 response_id : {completed_response.id}')


# 5. 두번째 입력 - 이전 대화(1박2일 코스)를 이어서 변경 요청
print()
follow_up = input('추가 요청을 입력하세요 (예: 2박 3일 여행코스로 변경해줘) >> ')
second_response = create_turn(follow_up, previous_id=completed_response.id)

print()
# 스트리밍 응답 받기
for event in second_response:
    if event.type == 'response.output_text.delta':
        pieces.append(event.delta)                # 부분적인정보를 리스트에 저장
        print(event.delta, end='', flush=True)    # 바로 출력
    elif event.type == 'response.completed':
        completed_response2 = event.response      # 완료정보를 저장
        print()
        print(f'두번째 response_id : {completed_response2.id}')

finished_time = time.perf_counter()  # 시간생성-종료시간.

# 6. 완료정보 확인
all_txt = ''.join(pieces)
print('전체 글자수 : ', len(all_txt))
print('첫번째 id : ', completed_response.id)
print('두번째 id : ', completed_response2.id)
print('첫번째 응답까지 걸린 시간 : ', first_delta_at - started_time)
print('실행시간 : ', finished_time - started_time)
# 여행감색
# 여행지를 입력하면
# 여행제목, 여행기간,교통편, 일정, 이동시간, 식사장소, 여행장소
# pydantic Json형태로 리턴받아 출력하시오.
# 모더레이션도 포함해서 구현하시오.

import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI
from pydantic import BaseModel, Field


# 리턴받을 데이터 구조 정의
# Activity : 활동 -> 일정하나(여행장소,이동시간,식사장소)
class Activity(BaseModel):    
    day: int = Field(ge=1, le=7, description="몇 일차 일정인지 (1~7)")
    place : str = Field(description= "여행장소 - 방문할 장소 이름")
    ttime: int = Field(ge=0, le=3000, description="이전 장소에서 이동시간(분)")
    eat_place: str = Field(description="식사장소 - 근처 식당 또는 음식 종류")
    plan: str = Field(description="이 장소에서 하는 일정 설명")

# 전체 여행 계획구조( 안에 activity 리스트를 품고 있음)
#travelplan : 수업안 -> 여행계획(여행제목,여행기간,교통편,일정목록)
class travleplan(BaseModel):
    title : str =Field(description="여행제목")
    period : str=Field(description="여행기간 (예: 2박3일)")
    transport : str = Field(description="주요 교통편 (예: KTX,자동차,버스)")
    activities:list[Activity] = Field(
        min_length=2,
        max_length=6,
        description="일정 - 순서대로 방문할 2~6개의 일정",
    )

# 파일불러오기
load_dotenv()
api_key = os.getenv('open_ai_key')

client = OpenAI(api_key=api_key)

# 모더레이션 : 입력에 위험한 내용이 있는지 검사
def is_flagged(text:str) ->bool:    
    try :
        moderation = client.moderations.create(
            model='omni-moderation-latest',
            input= text
        )
    except Exception as e:
        print(f'에러코드 :{e}')
        raise RuntimeError('모더레이션 체크 실패')
    return moderation.results[0].flagged
    # 모더레이션 검사 후 실패하면 except로 가서 runtimeerror를 낸다.



# 데이터 입력 받기
def read_safe_request(prompt: str) -> str:
    user_request = input(prompt).strip()
    if not user_request:
        raise ValueError('입력값이 없습니다. 다시 입력하세요.')

    if is_flagged(user_request):
        print('입력값이 위험한 내용입니다. 다시 입력하세요.')
        raise SystemExit(0)

    return user_request
    # 빈공백은 valueerror, input받은것은 공백제거,위험한 내용이면 메세릴 출력하고 프로그램 종료
    # 통과하면 입력값 돌려주기

# 모더레이션 검사
try :
    first_request = read_safe_request(
        '첫번째 여행지를 입력하세요 (예 : 부산 2박 3일 )>>'
    )
    print('첫번쨰 입력내용 안전검사 : 통과')

except Exception as e:
    print(f'에러코드 :{e}')
    raise SystemExit(0)


# 모델에게 보낼 입력 구성
CACHE_POLICY_LINE = (
    "여행 일정은 이동 동선이 짧은 순서로 구성하고, 장소 사이 디오시간을 분 단위로 적습니다."
    "식사장소는 방문 장소 근처에서 고르고, 하루 일정이 무리하지 않도록 휴식 시간을 고려합니다."
    "교통편은 여행지까지 가는 방법과 현지 이동 방법을 함계 고려하고 안전을 우선합니다."
    "여행자는 결과를 그대로 사용하지 않고 실제 운영시간과 교통 상황을 다시 확인합니다."
)    # 여행설계 지침


# 지침을 01~25 까지 25번 반복, 캐시는 1024토큰 이상이어야 저장되기 때문
CACHE_REFERENCE ='\n'.join(
    f'공통설계기준 : {index:02d}:{CACHE_POLICY_LINE}' for index in range(1,26))


# 모델에게 주는 역할과 규칙
DEVELOPER_GUIDE = f'''
당신은 여행 일정 설계 전문가입니다.
반드시 TravelPlan 스키마를 따릅니다.
일정은 이동 순서대로 작성하고, 각 일정마다 이동시간(분)과 식사장소를 넣습니다.
입력과 관련 없는 정보를 임의로 만들지 않습니다.
[ 공통 여행 설계 참고 자료 ]
{CACHE_REFERENCE}
'''.strip()

CACHE_KEY = 'travle_planner_v1'

#보낼 메세지 만들기
def bulid_cached_input(user_request: str) -> list[dict[str, object]]:
    return[
        {
            'type':'message',
            'role':'developer',
            'content':[
                {
                    'type':'input_text',
                    'text': DEVELOPER_GUIDE,
                    'prompt_cache_breakpoint':{'mode':'explicit'},
                    # prompt_cache_breakpoint : 여기까지를 캐시로 저장하라는 뜻
                }
            ],
        },
        {
            'type':'message',
            'role':'user',  # 사용자가 입력한 여행지
            'content':[
                {
                    'type':'input_text',
                    'text':user_request
                }
            ],
        },
    ]


# 모델요청
def create_travel_plan(user_request : str):
    try:
        response = client.responses.parse(
            model='gpt-5.6',
            input=bulid_cached_input(user_request),
            text_format=travleplan,
            max_output_tokens=1500,
            prompt_cache_key=CACHE_KEY,
        )
    except:
        raise RuntimeError('구조화된 수업안을 만들지 못했습니다.')

    plan = response.output_parsed
    if plan is None:
        raise RuntimeError('구조화된 수업안을 만들지 못했습니다.')

    return response,plan


# 화면 출력
def print_travel_plan(label:str, plan:travleplan) -> None:
    print()
    print(f'{label}')
    print(f'여행제목 : {plan.title}')
    print(f'여행기간 : {plan.period}')
    print(f'교통편 : {plan.transport}')

    for index, activity in enumerate(plan.activities,start=1):
        print()
        print(f'[일정{index}]{activity.day}일차')
        print(f'여행장소 : {activity.place}')
        print(f'이동시간 : {activity.ttime}분')
        print(f'식사장소 : {activity.eat_place}')
        print(f'일정내용 : {activity.plan}')

# 캐시 사용량
#getattr: getattr(객체,'이름',기본값) - 값이 있으면 꺼내고,없으면 기본값
def get_cache_metrics(response) -> tuple[int,int]:
    ''' 응답에서 캐시 읽기와 쓰기 토큰 '''
    input_details = getattr(response.usage,'input_tokens_details',None)
    if input_details is None:
        return 0.0

    #캐시 읽기토근,쓰기토근 두개를 돌려줌
    cached_tokens = getattr(input_details,'cached_tokens',0) or 0
    cache_write_tokens = getattr(input_details,'cache_write_tokens',0) or 0
    return cached_tokens,cache_write_tokens

# 첫번째 요청결과
try:
    first_response, first_plan = create_travel_plan(first_request)
except Exception as e:
    print(f'에러코드 :{e}')
    raise SystemExit(0)

# 화면 출력
print_travel_plan('첫번째 여행 계획', first_plan)

first_cached_tokens, first_cache_write_tokens = get_cache_metrics(first_response)

print()
print('[첫번째 요청 캐시 사용량]')
print(f'캐시 읽기 토큰 : {first_cached_tokens}')
print(f'캐시 쓰기 토큰 : {first_cache_write_tokens}')


# 두번째 요청결과
try:
    # 모더레이션 검사
    second_request = read_safe_request('\n두번째 여행지를 입력하세요. >> ')
    print('두번째 입력 안전 검사 : 통과')
    # 모델요청
    second_response, second_plan = create_travel_plan(second_request)
except Exception as e:
    print(f'에러코드 :{e}')
    raise SystemExit(0)

# 화면 출력
print_travel_plan('두번째 여행 계획', second_plan)

second_cached_tokens, second_cache_write_tokens = get_cache_metrics(second_response)

print()
print('[두번째 요청 캐시 사용량]')
print(f'캐시 읽기 토큰 : {second_cached_tokens}')
print(f'캐시 쓰기 토큰 : {second_cache_write_tokens}')
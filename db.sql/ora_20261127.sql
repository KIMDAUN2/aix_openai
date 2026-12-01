select * from board;

-- bno 1~10 까지 가져오기
select * from board
where bno >=11 and bno<=20;

select * from board
where bno between 1 and 10;

-- 3,4,5,6,7,11,20,22,23,26,35,36,38,49,54
delete board where bno =6;

-- 삭제 후에는 개수 10개가 아님 그 안에 든 숫자만 확인 가능
select * from board 
where bno between 1 and 10;



-- rownum
-- 임시번호,where를 통과핸 행에만 임시번호를 붙힘.

-- 10개 가져오기
select rownum,a.* from board a
where rownum >=1 and rownum <=10;

select * from (select rownum rnum,a.* from board a)
where rnum>=11 and rnum<=20;

--11~20 출력
select * from(
select rownum rnum,b.* from
(select * from board a order by id desc) b
)
where rnum between 11 and 20;

-- 합계점수가 가장 높은 학생 11번에서20번 출력 

-- 1. 합계컬럼을 만들어 정렬
select (kor+eng+math) total
from stuscore
order by total desc;
 
-- 2. 합계 점수 11번~20번 출력
select * from(
select rownum rnum, b.* from
(select a.*,(kor+eng+math) total from stuscore a 
order by total desc) b)
where rnum>=11 and rnum<=20;


-- row_number() over() : 정렬을 먼저 한 후 번호부여
-- rownum : 번호를 먼저 부여 한 후 정렬
select * from(
select row_number() over(order by (kor+eng+math) desc) rnum,a.*
from stuscore a)
where rnum >=11 and rnum <=20 ; 

-- rank 순위
-- rank() 동일점수가 있을때 중복순위 개수만큼 다음 순위가 증가됨.
-- dense_rank () : 중복순위가 존재해도 다음순위 표시
select dense_rank() over(order by (kor+eng+math) desc), kor+eng+math from stuscore
;

select * from stuscore;

alter table stuscore add total number(3);

-- update (total)
update stuscore set total = kor+eng+math;
select * from stuscore;
-- (rank 컬럼의 값이 있었다면 다 지우기)
update stuscore set rank=null;
commit;
-- rank컬럼의 타입을 바꿈
alter table stuscore modify rank number(3);
desc stuscore;

-- rank() over() 사용해서 rank컬럼에다가 등수를 입력
select name,total,rank() over(order by total desc) ranks,rank
from stuscore;

-- 합계점수를 update 사용해서 입력
update stuscore set total = kor+eng+math;   --total컬럼에 값 넣기
select name,total,rank() over(order by total desc) ranks from stuscore;
select rank() over(order by total desc) rank from stuscore;
update stuscore set rank = (
select rank() over(order by total desc) rank from stuscore  
);


update stuscore a set rank = (
select ranks from(
select name,rank() over(order by total desc) ranks from stuscore
)b
where a.name =b.name
); 


select no,name,rank from stuscore a;
select no,name,rank() over(order by total desc) ranks from stuscore b;

update stuscore a set rank=1;
update stuscore a set rank = (
select ranks from 
(select name,rank() over(order by total desc) ranks from stuscore)b
where a.name=b.name
);

select * from stuscore
order by rank;


create table employees2 as select * from employees;

select * from employees2;

-- rank의 컬럼 생성하고,
-- 월급이 높은 순으로 rank를 입력하시오.

-- 1. 컬럼생성
alter table employees2 add rank number(3);
select * from employees2;

-- 2. 등수가 어떻게 나오는지 확인
select employee_id,salary,rank() over(order by salary desc)ranks
from employees2;

-- 2-1.실제 출력의 등수 확인 
select employee_id,salary from employees2
where salary=24000;

-- 3. rank컬럼에 월급 높은 순으로 등수 나올 수 있게 입력
update employees2 a set rank = (
select ranks from
(select employee_id,rank() over(order by salary desc) ranks
from employees2) b
where a.employee_id = b.employee_id
);

select employee_id,salary, rank from employees2;

select * from students;
select * from stuscore;
select * from sturank;




-- member 테이블 rank생성하고,------------------------------
-- board bhit가 높은 순으로 순위를 부여해서,
-- member,board 테이블의 rank에 입력하시오.
-- id가 동일
select * from member;
select * from board;

-- board bhit로 정렬
select bhit from board
order by bhit;

--member rank테이블 생성
alter table member add rank number(3);
select * from member;

update member a set rank = (
select ranks from
(select id,rank () over(order by bhit desc) ranks
from board) b
where a.id = b.id);

select id,rank from member
order by rank;
-- board에 채우기--------------------------------
alter table board add rank number(3);

select bhit from board
order by bhit;

update board a set rank = (
select ranks from
(select id,bhit,rank () over(order by bhit desc) ranks
from board) b
where a.id = b.id);

select id,bhit,rank from board
order by bhit desc;
-----------------------------------------------


select * from stuscore;
select id,count(bhit) from board
group by id;


--rownum
select school, count(school) cnt
from stuscore
group by school
order by count(school);

select rownum ,a.* from(
select school,count(school) cnt from stuscore
group by school
order by school) a;


-- 그룹별 등수가능) partition
select * from stuscore;
select school,total,rank() over(
partition by  school
order by total desc
) ranks
from stuscore;


-- kor50점이상 출력
select * from stuscore
where kor>=50;

-- kor50점 +eng 80이상인 사람 출력
select * from
(select * from stuscore
where kor>=50
)
where eng >=80;


------------------------------------------------------------------------------------------------------------------------
-- 선생님 자료
select * from board;

-- bno 1~10까지 가져오기
select * from board
where bno>=11 and bno<=20;

select * from board
where bno between 1 and 10;

-- 3,4,5,6,7,11,20,22,23,26,35,36,38,49,54
delete board where bno=6;
commit;
-- 10개
-- 1~10개

select * from board
where bno between 1 and 10;

-- rownum
select rownum,a.* from board a
where rownum>=11 and rownum<=20
;

select * from (select rownum rnum,a.* from board a)
where rnum>=11 and rnum<=20
;

-- 11-20까지 출력하시오.
select rownum rnum,b.* from
(select * from board a order by id desc) b
;

--
select * from
(select rownum rnum,b.* from
(select * from board a order by id desc) b)
where rnum>=11 and rnum<=20
;

-- 합계점수가 가장 높은 학생 11-20위를 앞에 번호를 부여해서 출력하시오
select (kor+eng+math) total from stuscore
order by total desc;

select * from ( select rownum rnum, b.* from
( select a.*,(kor+eng+math) total from stuscore a
order by total desc ) b) where rnum>=11 and rnum<=20
;

-- row_number() over () : 정렬을 먼저 한후 번호부여
-- rownum : 번호를 먼저 부여한 후 정렬
select * from (
select row_number() over (order by (kor+eng+math) desc) rnum,a.*
from stuscore a) where rnum>=11 and rnum<=20
;

-- rank순위
-- rank() 동일점수가 있을때 중복순위 개수만큼 다음 순위가 증가됨.
-- dense_rank() : 중복순위가 존재해도 다음순위 표시
select dense_rank() over(order by (kor+eng+math) desc),kor+eng+math from stuscore a
;

select * from stuscore;

alter table stuscore add total number(3);

-- update
update stuscore set total = kor+eng+math;
select * from stuscore;

update stuscore set rank=null ;
commit;
alter table stuscore modify rank number(3);
desc stuscore;
select * from stuscore;

-- rank() over() 사용해서 rank컬럼 등수를 입력
select name,total,rank() over(order by total desc) ranks,rank
from stuscore;

-- 합계점수를 update사용해서 입력
update stuscore set total = kor+eng+math;
select name,total,rank() over(order by total desc) ranks from stuscore;
select rank() over(order by total desc) ranks from stuscore;
update stuscore set rank = (
select rank() over(order by total desc) ranks from stuscore
);

update stuscore a set rank = (
select ranks from (
select ranks from(
select name,rank() over(order by total desc) ranks from stuscore;
) b
where a.name = b.name
);


select no,name,rank from stuscore a;
select no,name,rank() over(order by total desc) ranks from stuscore b;

update stuscore a set rank=1;
update stuscore a set rank = (
select ranks from
(select name,rank() over(order by total desc) ranks from stuscore) b
where a.name=b.name
);

select * from stuscore
order by rank;

create table employees2 as select * from employees;

select * from employees2;

-- employees2테이블에서 rank의 컬럼을 생성하고,
-- 월급이 높은 순으로 rank를 입력하시오.
select salary, rank, rank() over(order by salary desc) ranks
from employees2;
-- 테이블생성
alter table employees2 add rank number(4);

select employee_id,salary from employees2
where salary=24000;

update employees2 a set rank=(
select ranks from
(select employee_id,rank() over(order by salary desc) ranks from
employees2) b
where a.employee_id = b.employee_id
);

select employee_id,salary,rank from employees2;

select * from students;
select * from stuscore;
select * from sturank;

-- member테이블 rank생성하고,
-- board bhit가 높은 순으로 순위를 부여해서,
-- member테이블의 rank에 입력하시오.

alter table member add rank number(3);

alter table board add rank number(3);


-- board테이블의 rank컬럼에 등수를 입력
select * from board;
select bhit,rank() over(order by bhit desc) from board;
update board a set rank = (
select ranks from (
select id,rank() over(order by bhit desc) ranks from board
) b
where a.id = b.id
);
select * from member;
--member테이블
update member a set rank = (
select rank from ( select id,rank from board ) b
where a.id = b.id)
;

select rank from member;


select * from stuscore;

select id,count(bhit) from board
group by id;

select school,count(school) cnt from stuscore
group by school
order by school
;

-- rownum

select rownum,a.* from (
select school,count(school) cnt from stuscore
group by school
order by school
) a;

-- 그룹별 등수가능
select * from stuscore;
select school,total,rank() over(
partition by school
order by total desc
) ranks
from stuscore;






select rownum rnum,school,count(school) cnt from stuscore
group by school
order by school;

-- kor 50점이상을 출력하시오.
select * from stuscore
where kor>=50;

-- kor 50점이상, eng 80점이상을 출력하시오.
select * from
(
select * from stuscore
where kor>=50
)
where eng>=80;

select * from member;

select a.bno, b.nickname
from board a, member b
where a.id = b.id
order by a.bno;

-- employees,departments
--사원명,월급,부서번호,부서이름 출력
select * from employees;
select * from departments;
-- emp_name,salary,department_id,deparment_name 
select emp_name,salary,b.department_id,department_name
from employees a, departments b
where a.department_id = b.department_id;

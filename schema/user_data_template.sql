-- 유물 마스터 작성 예시
-- relic_kind: 일반 / 심도
-- effect_text: 유물 종류 설명 (선택, 백과사전용)
-- 판마다 실제 스탯은 기록 추가 화면에서 칸별로 입력

INSERT INTO item (item_id, name, category, relic_kind, effect_text, description) VALUES
(1, '유물 이름 예시', 'RELIC', '일반', '일반 유물 예시', ''),
(2, '심도 유물 예시', 'RELIC', '심도', '심도 유물 예시', '');

-- 기록 추가 화면 입력 규칙
-- 일반 1번칸: 유물 선택 + 스탯 1, 2, 3 (빈칸 가능)
-- 일반 2번칸: 유물 선택 + 스탯 1, 2
-- 일반 3번칸: 유물 선택 + 스탯 1, 2, 3
-- 심도도 동일 (3칸)

-- 보스 추가
-- INSERT INTO boss (boss_id, name, weakness_hint, notes) VALUES (2, '보스 이름', NULL, NULL);

-- 무기 추가 (나중에)
-- INSERT INTO item (item_id, name, category, relic_kind, effect_text, description) VALUES
-- (100, '무기 이름', 'WEAPON', NULL, '', '');

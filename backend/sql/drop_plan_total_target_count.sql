-- ======================================================
-- 增量变更：彻底移除 end_mode=1（按打卡次数结束）遗留结构
-- 适用：已执行 add_plan_repeat_modes.sql 的环境，按时间顺序执行本脚本
-- 说明：
--   1. 存量 end_mode=1 计划统一归一为 2（长期不结束），保持提醒永续
--   2. 删除仅服务于按次数结束的 total_target_count 列
-- ======================================================

USE `wuzuniao_yao`;

UPDATE `checkin_plans` SET `end_mode` = 2 WHERE `end_mode` = 1;

ALTER TABLE `checkin_plans`
  DROP COLUMN IF EXISTS `total_target_count`;

ALTER TABLE `checkin_plans`
  MODIFY COLUMN `end_mode` TINYINT NOT NULL DEFAULT 0
    COMMENT '结束方式：0-按end_date，2-长期不结束（end_date存9999-12-31哨兵）',
  MODIFY COLUMN `end_date` DATE NOT NULL
    COMMENT '计划结束日期（end_mode=2时存9999-12-31哨兵，按模式分支处理）';

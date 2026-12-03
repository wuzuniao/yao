-- ======================================================
-- 增量变更：打卡计划频率类型（每天 / 指定日期 / 按上次打卡间隔）
-- 适用：已按旧版 create_yao_db.sql 建库的环境，按时间顺序执行本脚本
-- 说明：
--   repeat_type=0 每天（默认，存量行为不变）
--   repeat_type=1 指定日期：日期存 plan_repeat_dates，首末日期即起止日期
--   repeat_type=2 按上次打卡间隔：repeat_interval_days + next_remind_date
-- ======================================================

USE `wuzuniao_yao`;

ALTER TABLE `checkin_plans`
  ADD COLUMN IF NOT EXISTS `repeat_type` TINYINT NOT NULL DEFAULT 0
    COMMENT '频率类型：0-每天，1-指定日期，2-按上次打卡间隔' AFTER `repeat_weekdays`,
  ADD COLUMN IF NOT EXISTS `repeat_interval_days` INT NULL
    COMMENT '按上次打卡间隔的天数（repeat_type=2时生效，首次提醒=开始日期+间隔）' AFTER `repeat_type`,
  ADD COLUMN IF NOT EXISTS `next_remind_date` DATE NULL
    COMMENT '下次提醒日期（repeat_type=2时维护；到期未打卡每天提醒，打卡后=打卡日+间隔）' AFTER `repeat_interval_days`;

ALTER TABLE `checkin_plans`
  MODIFY COLUMN `repeat_weekdays` TINYINT NOT NULL DEFAULT 127
    COMMENT '重复星期位掩码：兼容字段，新计划恒为127（每天）；历史数据可能为31/96';

CREATE TABLE IF NOT EXISTS `plan_repeat_dates` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '记录ID',
  `plan_id` BIGINT NOT NULL COMMENT '所属计划ID（关联 checkin_plans.id）',
  `repeat_date` DATE NOT NULL COMMENT '指定打卡日期',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE INDEX `uk_plan_date` (`plan_id`, `repeat_date`),
  INDEX `idx_plan_id` (`plan_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='计划指定打卡日期清单（repeat_type=1）';

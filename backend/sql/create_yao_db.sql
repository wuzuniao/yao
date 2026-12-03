-- ======================================================
-- 数据库名称：wuzuniao_yao
-- 用途：存储"无足鸟按时吃药打卡"小程序的计划、通知、打卡记录等业务数据
-- 字符集：utf8mb4，排序规则：utf8mb4_unicode_ci
-- ======================================================

-- 创建数据库（若已存在则跳过）
CREATE DATABASE IF NOT EXISTS `wuzuniao_yao`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `wuzuniao_yao`;

-- ------------------------------------------------------
-- 表：checkin_plans（打卡计划表）
-- 说明：用户创建的每个打卡计划，包含时间范围、状态等
-- ------------------------------------------------------
CREATE TABLE `checkin_plans` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '计划ID',
  `user_id` BIGINT NOT NULL COMMENT '创建者用户ID（关联 users.id）',
  `name` VARCHAR(100) NOT NULL COMMENT '计划名称',
  `remark` VARCHAR(255) NULL COMMENT '备注/描述',
  `start_date` DATE NOT NULL COMMENT '计划开始日期',
  `end_date` DATE NOT NULL COMMENT '计划结束日期（end_mode=2时存9999-12-31哨兵，按模式分支处理）',
  `repeat_weekdays` TINYINT NOT NULL DEFAULT 127 COMMENT '重复星期位掩码：兼容字段，新计划恒为127（每天）；历史数据可能为31/96',
  `repeat_type` TINYINT NOT NULL DEFAULT 0 COMMENT '频率类型：0-每天，1-指定日期，2-按上次打卡间隔',
  `repeat_interval_days` INT NULL COMMENT '按上次打卡间隔的天数（repeat_type=2时生效，首次提醒=开始日期+间隔）',
  `next_remind_date` DATE NULL COMMENT '下次提醒日期（repeat_type=2时维护；到期未打卡每天提醒，打卡后=打卡日+间隔）',
  `end_mode` TINYINT NOT NULL DEFAULT 0 COMMENT '结束方式：0-按end_date，2-长期不结束（end_date存9999-12-31哨兵）',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-进行中，2-暂停，0-已结束',
  `priority` INT NOT NULL DEFAULT 3 COMMENT '优先级：数字越小优先级越高（范围0-3，默认3）',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  INDEX `idx_user_id` (`user_id`),
  INDEX `idx_status` (`status`),
  INDEX `idx_user_status_priority` (`user_id`, `status`, `priority`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='打卡计划主表';

-- ------------------------------------------------------
-- 表：plan_repeat_dates（计划指定打卡日期表）
-- 说明：repeat_type=1（指定日期）时生效，仅这些日期需要打卡；
--       开始日期=最小日期、结束日期=最大日期，最后一日次日计划自动结束
-- ------------------------------------------------------
CREATE TABLE `plan_repeat_dates` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '记录ID',
  `plan_id` BIGINT NOT NULL COMMENT '所属计划ID（关联 checkin_plans.id）',
  `repeat_date` DATE NOT NULL COMMENT '指定打卡日期',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE INDEX `uk_plan_date` (`plan_id`, `repeat_date`),
  INDEX `idx_plan_id` (`plan_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='计划指定打卡日期清单（repeat_type=1）';

-- ------------------------------------------------------
-- 表：plan_notification_times（每日通知时间点表）
-- 说明：每个计划可设置多个通知时刻（如 08:00、20:00）
-- ------------------------------------------------------
CREATE TABLE `plan_notification_times` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '时间点ID',
  `plan_id` BIGINT NOT NULL COMMENT '所属计划ID（关联 checkin_plans.id）',
  `notification_time` TIME NOT NULL COMMENT '每日通知时刻（HH:MM:SS）',
  `followup_count` INT NOT NULL DEFAULT 3 COMMENT '提醒总次数（含准时）：3=默认三段式（准时+10分钟+1小时或中点），1/2=自定义等间隔',
  `followup_interval_min` INT NOT NULL DEFAULT 10 COMMENT '自定义等间隔分钟（5-60，followup_count=3时不生效）',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  INDEX `idx_plan_id` (`plan_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='每个计划的多个通知时间点';

-- ------------------------------------------------------
-- 表：notification_channels（通知渠道配置表）
-- 说明：用户预配置的各种通知方式（站内信、邮件、微信、App推送等）
-- 存储规范：
--   - 站内信：channel_type='站内信'，channel_value=用户ID（字符串形式）
--   - 邮件：channel_type='邮件'，channel_value=JSON 字符串（含 smtp_host/smtp_port/email/password 字段）
--   - 微信：channel_type='微信'，channel_value=JSON 字符串（一次性订阅额度：granted/sent）
--   - App推送：channel_type='App推送'，每用户仅一行，多设备共存于同一 JSON 数组中
--       channel_value = {"device_tokens":[{"token":"友盟设备token","platform":"android|ios","fail_count":0}]}
--       fail_count 为连续下发失败次数，成功归零，累计满 3 次剔除该设备；数组清空则删除整行
-- ------------------------------------------------------
CREATE TABLE `notification_channels` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '渠道ID',
  `user_id` BIGINT NOT NULL COMMENT '所属用户ID（关联 users.id）',
  `channel_type` VARCHAR(20) NOT NULL COMMENT '通知类型（站内信、邮件、微信、App推送）',
  `channel_value` TEXT NOT NULL COMMENT '通知值（站内信存用户ID；邮件存 SMTP JSON；微信存额度 JSON；App推送 存设备token数组 JSON）',
  `enabled` BOOLEAN NOT NULL DEFAULT TRUE COMMENT '是否启用（true-启用，false-停用）',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  INDEX `idx_user_id` (`user_id`),
  INDEX `idx_user_type` (`user_id`, `channel_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户通知渠道配置（可复用于多个计划）';

-- ------------------------------------------------------
-- 表：plan_notification_channels（计划-通知渠道关联表）
-- 说明：多对多关联，一个计划可绑定多个渠道，一个渠道可用于多个计划
-- ------------------------------------------------------
CREATE TABLE `plan_notification_channels` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '关联记录ID',
  `plan_id` BIGINT NOT NULL COMMENT '计划ID（关联 checkin_plans.id）',
  `channel_id` BIGINT NOT NULL COMMENT '渠道ID（关联 notification_channels.id）',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '关联创建时间',
  PRIMARY KEY (`id`),
  UNIQUE INDEX `uk_plan_channel` (`plan_id`, `channel_id`),
  INDEX `idx_plan_id` (`plan_id`),
  INDEX `idx_channel_id` (`channel_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='计划与通知渠道的绑定关系（多对多）';

-- ------------------------------------------------------
-- 表：notification_logs（通知发送记录表）
-- 说明：记录每次系统触发的通知发送结果，用于追踪和重试
-- ------------------------------------------------------
CREATE TABLE `notification_logs` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '日志ID',
  `plan_id` BIGINT NOT NULL COMMENT '关联计划ID（checkin_plans.id）',
  `channel_id` BIGINT NOT NULL COMMENT '使用的渠道ID（notification_channels.id）',
  `plan_time_id` BIGINT NULL COMMENT '触发该通知的提醒时间点ID（plan_notification_times.id，用于催办去重）',
  `user_id` BIGINT NOT NULL COMMENT '接收者用户ID（冗余，方便查询）',
  `send_time` DATETIME NOT NULL COMMENT '发送时间（实际触发时间）',
  `notify_date` DATE NULL COMMENT '通知归属日期（提醒时间所在日，跨天催办去重用）',
  `status` TINYINT NOT NULL COMMENT '发送状态：0-成功，1-失败，2-未读',
  `trigger_type` TINYINT NOT NULL DEFAULT 0 COMMENT '触发类型：0-准时；默认三段式（followup_count=3）1-超10分钟、2-1小时或中点；自定义等间隔（count=2）1-提醒时间+间隔分钟',
  `error_msg` VARCHAR(255) NULL COMMENT '失败时的错误信息',
  PRIMARY KEY (`id`),
  INDEX `idx_plan_id` (`plan_id`),
  INDEX `idx_channel_id` (`channel_id`),
  INDEX `idx_user_status` (`user_id`, `status`) COMMENT '未读热路径：未读扫描/未读计数/全部已读按 user_id+status 过滤',
  INDEX `idx_send_time` (`send_time`),
  INDEX `idx_dedup` (`plan_time_id`, `trigger_type`, `notify_date`, `channel_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='通知发送历史日志';

-- ------------------------------------------------------
-- 表：checkin_records（打卡记录表）
-- 说明：存储用户每次实际打卡的操作记录
-- ------------------------------------------------------
CREATE TABLE `checkin_records` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '记录ID',
  `user_id` BIGINT NOT NULL COMMENT '打卡用户ID（关联 users.id）',  
  `plan_id` BIGINT NOT NULL COMMENT '所属计划ID（checkin_plans.id）',
  `plan_time_id` BIGINT NOT NULL COMMENT '对应的通知时间点ID（plan_notification_times.id）',
  `actual_time` DATETIME NOT NULL COMMENT '实际打卡时间戳',
  PRIMARY KEY (`id`),
  INDEX `idx_user_plan_actual` (`user_id`, `plan_id`, `actual_time`) COMMENT '用户+计划+时间戳范围索引（用于日期范围查询）',
  INDEX `idx_user_actual` (`user_id`, `actual_time`) COMMENT '用户+时间戳范围索引（用于跨计划日期范围查询）',
  INDEX `idx_plan_id` (`plan_id`),
  INDEX `idx_plan_time_id` (`plan_time_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户打卡记录（支持多个时间点）';

-- 注：announcements（全站公告表）已随「公告管理迁移 auth」（2026-10-02）废弃——
-- 公告内容与已读状态收口 auth 库，前端直连 auth /api/v1/announcements/* 查询；
-- 存量库执行 DROP TABLE IF EXISTS `announcements`; 清理（数据不迁移）。

-- 注：旧版 merge_sync_tasks（账号合并同步任务表）已随「账号别名与合并改造」（2026-10-01）
-- 废弃——合并完全收敛在 auth 内部，本服务零合并逻辑；存量库中的残留行永久接受，不再清理。

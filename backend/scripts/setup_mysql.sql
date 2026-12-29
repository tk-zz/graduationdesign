-- 用 MySQL root 执行一次，创建应用数据库和专用账号。
-- 适用于已有 MySQL 8（3306）或 Docker 场景；项目专用本地实例由 local_mysql.ps1 自动创建。
CREATE DATABASE IF NOT EXISTS tide
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS tide_test
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'tide'@'%' IDENTIFIED BY 'tide';
ALTER USER 'tide'@'%' IDENTIFIED BY 'tide';
GRANT ALL PRIVILEGES ON tide.* TO 'tide'@'%';
GRANT ALL PRIVILEGES ON tide_test.* TO 'tide'@'%';

CREATE USER IF NOT EXISTS 'tide'@'localhost' IDENTIFIED BY 'tide';
ALTER USER 'tide'@'localhost' IDENTIFIED BY 'tide';
GRANT ALL PRIVILEGES ON tide.* TO 'tide'@'localhost';
GRANT ALL PRIVILEGES ON tide_test.* TO 'tide'@'localhost';

FLUSH PRIVILEGES;

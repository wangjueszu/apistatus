# 部署指南 / Deployment Guide

## GitHub 推送准备 / GitHub Push Preparation

### 1. 创建 GitHub 仓库 / Create GitHub Repository

在 GitHub 上创建一个新的仓库，然后运行以下命令：

```bash
# 添加远程仓库 / Add remote repository
git remote add origin https://github.com/your-username/api-status-dashboard.git

# 推送到 GitHub / Push to GitHub
git branch -M main
git push -u origin main
```

### 2. 环境配置检查清单 / Environment Configuration Checklist

推送到 GitHub 前，确保：

- [ ] `.env` 文件已被 `.gitignore` 排除
- [ ] 所有敏感信息都在 `.env.example` 中用占位符表示
- [ ] 更新了 README 中的仓库地址

### 3. 生产部署前的安全检查 / Security Check Before Production

- [ ] 修改 `JWT_SECRET_KEY` 为强密钥
- [ ] 更改 `DEFAULT_ADMIN_PASSWORD`
- [ ] 确保远端数据库用户只有读权限
- [ ] 配置 HTTPS 证书
- [ ] 设置防火墙规则

## 快速部署命令 / Quick Deployment Commands

```bash
# 克隆仓库 / Clone repository
git clone https://github.com/your-username/api-status-dashboard.git
cd api-status-dashboard

# 配置环境 / Configure environment
cp .env.example .env
# 编辑 .env 文件 / Edit .env file

# 启动系统 / Start system
chmod +x scripts/start.sh
./scripts/start.sh

# 测试连接 / Test connections
python scripts/test-connection.py
```

## 版本管理 / Version Management

当前版本：v1.0.0 - 初始发布

### 发布新版本 / Release New Version

```bash
# 创建版本标签 / Create version tag
git tag -a v1.0.0 -m "Release version 1.0.0 - Initial stable release"
git push origin v1.0.0

# 查看所有标签 / View all tags  
git tag -l
```

## 更新部署 / Update Deployment

```bash
# 拉取最新代码 / Pull latest code
git pull origin main

# 重新构建和启动 / Rebuild and restart
docker-compose down
docker-compose up -d --build

# 检查状态 / Check status
docker-compose ps
```
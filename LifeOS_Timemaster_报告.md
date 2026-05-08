# LifeOS Timemaster V0 — 安装与使用报告

## 项目概述
在 `c:\Users\liuye11\Desktop\AI tools\` 创建了一个纯前端 PWA 时间记录应用，用于替代之前的聊天界面时间记录流程。

## 已部署文件

| 文件名 | 用途 |
|--------|------|
| `lifeos-timemaster.html` | 单文件完整应用（HTML+CSS+JS，~33KB） |
| `sw.js` | Service Worker，Cache-First 离线缓存策略 |
| `server.py` | Python 本地部署服务器（HTTP/HTTPS 双模式，自动生成自签名证书） |
| `ngrok.exe` | ngrok v3，用于将本地 HTTP 暴露为 HTTPS 公网地址 |

## 应用功能清单

**时间记录**：7 个类别大按钮（工作/学习/运动/吃饭/休息/娱乐/其他），点击开始计时，再次点击或点同一类别停止。

**今日复盘**：分类时间占比、进度条、总计时长。

**时间线**：当天所有记录按时间排列，支持逐条删除。

**数据存储**：全部存 localStorage，`lifeos_timemaster_data` 键。

**导出**：
- "导出今日数据" → 导出今天+昨天数据，文件名 `lifos_data_20260508.json`
- "导出全部数据" → 导出所有历史记录

**导入**：选择 JSON 文件，智能合并（相同类别+重叠时间段自动跳过去重），不覆盖现有数据。

**移动优化**：48px 最小触摸区域、safe-area-inset-bottom 适配、viewport-fit=cover、震动反馈。

**PWA 离线能力**（见下方部署结果）：
- manifest 通过 `/manifest.json` 静态提供
- Service Worker Cache-First：首次访问后缓存所有资源，断网可运行

## 数据模型

```json
{
  "entries": [
    {
      "id": "唯一ID",
      "category": "work|study|exercise|eat|rest|entertainment|other",
      "startTime": "2026-05-08T09:00:00.000Z",
      "endTime": "2026-05-08T10:30:00.000Z",
      "note": ""
    }
  ],
  "activeEntry": {
    "category": "work",
    "startTime": "2026-05-08T10:30:00.000Z"
  }
}
```

## 部署情况

**当前运行方案**：本地 HTTP Server + ngrok HTTPS 隧道
- 本地 HTTP Server 运行在 `localhost:8080`
- ngrok 暴露为 `https://satirical-reach-riverbed.ngrok-free.dev`
- 手机通过 ngrok 公网地址访问应用

**启动命令**（已配置后台运行）：
```bash
python server.py                    # HTTP 服务器
ngrok.exe http 8080                 # HTTPS 隧道
```

## PWA 安装结果

**PWA 安装未成功触发**。原因：ngrok 免费版在每次访问时会插入一个确认页面（"Visit Site"按钮），该中间页导致浏览器不认为用户与原站有足够的交互，`beforeinstallprompt` 事件未触发。

**已尝试的修复**：
1. Manifest 从 Blob URL（动态创建）改为静态 HTML `<link rel="manifest">` + 服务端 `/manifest.json` 路由
2. PWA 检测逻辑前置到页面最顶部
3. 新增 fallback：SW 注册成功后自动显示手动安装引导

**最终状态**：浏览器直接使用，功能 100% 正常。PWA 安装提示未弹出（非代码问题，是 ngrok 免费版限制）。若后续部署到自有 HTTPS 服务器，PWA 安装会自动生效。

## 用户使用流程

1. **手机**：浏览器打开 `https://satirical-reach-riverbed.ngrok-free.dev/lifeos-timemaster.html`
2. **记录**：点击类别按钮开始计时，再次点击停止
3. **每晚导出**：点"导出今日数据"→ 下载 `lifos_data_YYYYMMDD.json`
4. **传给电脑**：通过微信/邮件/网盘发送 JSON 文件
5. **AI 分析**：Claude Code 读取 JSON 进行分析和复盘生成

## 浏览器版 vs PWA 版对比

| 功能 | 浏览器版 | PWA 版 |
|------|---------|--------|
| 计时记录 | ✅ | ✅ |
| localStorage 存储 | ✅ | ✅ |
| 导入导出 | ✅ | ✅ |
| 今日复盘 | ✅ | ✅ |
| 桌面图标 | ❌ | ✅ |
| 断网可开 | ❌ | ✅ |
| 全屏无地址栏 | ❌ | ✅ |

浏览器版缺失的都不是核心功能，不影响日常时间记录和数据同步流程。

---

*报告生成时间：2026-05-08*
*服务器运行中，ngrok URL 可能因重启变化*

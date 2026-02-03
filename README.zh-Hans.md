# 标准化照片重命名工具

- [English](README.md) | [中文](README.zh-Hans.md)

## 作者
ichenh (physchen.com)

## 版本
0.1.0

## 描述
一个将照片/视频文件名标准化为 "YYYYMMDD-original_filename" 格式的脚本。  
符合工业级 CLI 标准，具有幂等性（Idempotency）和安全性。

## 依赖
- Pillow（通过 `pip install pillow` 安装）

## 使用方式

```bash
python photo_renamer.py [目标目录] [选项]
```

### 选项：
- `-r, --recursive`    递归处理子目录（默认仅处理当前目录）。
- `-n, --dry-run`      预览模式：仅显示计划，不执行任何修改。
- `-y, --yes`          静默模式：自动确认，不进行交互式询问。
- `-v, --verbose`      详细模式：输出所有文件操作日志（默认仅显示进度条）。
- `-e, --ext <list>`    仅处理指定后缀，逗号分隔（例如：-e jpg,mp4,arw）。
- `-w, --rewrite`      强制重写：对已有日期前缀的文件重新计算日期。
- `-h, --help`         显示帮助信息。

## 警告：
**使用本工具下载未授权的版权材料是严格禁止的。用户需遵守目标网站的使用条款（TOS）。**

## 许可证
MIT 许可证

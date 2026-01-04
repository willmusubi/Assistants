# LLM-Based KOL Parser - 智能解析方案

## 🎯 设计理念

使用 **大语言模型（LLM）** 来理解 `kol.md` 文件的内容，然后自动提取结构化信息并生成搜索任务。这个方案提供了**最大的灵活性**。

## ✨ 优势

### 1. **灵活性最大**

- ✅ 可以处理各种格式的 markdown
- ✅ 支持自然语言描述
- ✅ 不需要严格的格式要求
- ✅ 可以理解上下文和语义

### 2. **易于扩展**

- ✅ 添加新的 KOL 时，只需要更新 markdown 文件
- ✅ 不需要修改代码
- ✅ 支持任意字段（X handle、网站、博客、播客等）

### 3. **智能理解**

- ✅ LLM 可以理解非结构化文本
- ✅ 自动生成搜索关键词
- ✅ 自动生成名称变体
- ✅ 处理格式不一致的情况

### 4. **容错性强**

- ✅ 即使格式略有不同也能正确解析
- ✅ 可以处理缺失的字段
- ✅ 可以处理中英文混合

## 📝 kol.md 文件格式

### 基本格式（所有字段都是可选的）

```markdown
1. KOL Name
   - x handle: @username
   - website: https://example.com
   - blog: https://blog.example.com
   - podcast: https://podcast.example.com
```

### 灵活格式示例

```markdown
# 只有 X handle

1. Naval Ravikant
   - x handle: @naval

# 只有网站

2. Some Author
   - website: https://author.com

# 多种信息源

3. Tech Influencer
   - x handle: @techguy
   - website: https://techguy.com
   - blog: https://blog.techguy.com
   - podcast: https://podcast.techguy.com

# 自然语言描述（LLM 也能理解）

4. AI Researcher
   - 他的 X 账号是 @airesearcher
   - 个人网站是 https://airesearcher.com
   - 还有一个博客在 https://blog.airesearcher.com
```

## 🔧 工作原理

### 1. LLM 解析阶段

```
kol.md (非结构化文本)
    ↓
LLM 理解内容
    ↓
提取结构化信息
    ↓
生成 JSON 格式
```

### 2. 信息提取

LLM 会提取：

- **KOL 名字**：完整名字
- **X handle**：Twitter/X 账号
- **Website**：个人网站
- **Blog**：博客地址
- **Podcast**：播客地址
- **Other sources**：其他标识符
- **Name variations**：名称变体（用于匹配）
- **Search keywords**：推荐的搜索关键词

### 3. 搜索任务生成

系统会根据 LLM 提取的信息：

1. 匹配搜索方向中提到的 KOL
2. 使用 LLM 生成的搜索关键词
3. 执行网络搜索
4. 分析结果

## 📊 输出格式

```json
{
  "Naval Ravikant": {
    "x_handle": "@naval",
    "website": "https://nav.al",
    "blog": null,
    "podcast": null,
    "other_sources": [],
    "name_variations": [
      "Naval Ravikant",
      "Naval",
      "Ravikant",
      "naval ravikant",
      "naval",
      "ravikant"
    ],
    "search_keywords": [
      "@naval twitter",
      "@naval x.com",
      "Naval Ravikant nav.al"
    ]
  }
}
```

## 🚀 使用方式

### 更新 KOL 信息

只需要编辑 `background/kol.md` 文件：

```markdown
6. New KOL
   - x handle: @newkol
   - website: https://newkol.com
```

系统会自动：

1. 使用 LLM 解析新信息
2. 生成搜索关键词
3. 在扫描时使用这些信息

### 不需要修改代码

- ✅ 添加新 KOL：只需更新 markdown
- ✅ 修改信息：只需更新 markdown
- ✅ 添加新字段：LLM 会自动识别

## 💡 最佳实践

### 1. 格式建议

虽然格式灵活，但建议使用：

```markdown
1. KOL Name
   - x handle: @username
   - website: https://example.com
```

### 2. 字段命名

- `x handle` 或 `X handle` 都可以
- `website`、`site` 都可以识别
- `blog`、`博客` 都可以识别

### 3. 自然语言

LLM 可以理解自然语言描述：

```markdown
1. AI Expert
   - 他的 Twitter 账号是 @aiexpert
   - 个人网站：https://aiexpert.com
```

## 🔄 与硬编码方案对比

| 特性     | 硬编码方案    | LLM 方案 ✅        |
| -------- | ------------- | ------------------ |
| 灵活性   | ❌ 低         | ✅ 高              |
| 格式要求 | ❌ 严格       | ✅ 灵活            |
| 扩展性   | ❌ 需要改代码 | ✅ 只需改 markdown |
| 容错性   | ❌ 低         | ✅ 高              |
| 智能理解 | ❌ 无         | ✅ 有              |
| 维护成本 | ❌ 高         | ✅ 低              |

## 📈 未来扩展

这个方案可以轻松扩展：

1. **支持更多字段**：LLM 会自动识别
2. **支持多语言**：LLM 可以理解多种语言
3. **支持复杂描述**：可以描述关系、标签等
4. **自动优化**：LLM 可以优化搜索关键词

## 🎉 总结

使用 LLM 解析方案，你获得了：

- ✅ **最大灵活性**：可以处理各种格式
- ✅ **易于维护**：只需更新 markdown 文件
- ✅ **智能理解**：LLM 理解语义和上下文
- ✅ **自动优化**：LLM 生成最佳搜索关键词

这就是为什么这个方案比硬编码更好的原因！

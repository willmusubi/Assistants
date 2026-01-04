"""
LLM-based KOL information parser.
This module uses LLM to intelligently parse KOL information from markdown files,
providing maximum flexibility and handling various formats.
"""
import os
import json
import logging
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

async def parse_kol_info_with_llm(project_root: Path, client: OpenAI) -> dict:
    """
    Use LLM to intelligently parse KOL information from kol.md file.
    This approach is more flexible and can handle various formats and natural language descriptions.
    
    Returns: {
        "KOL Name": {
            "x_handle": "@handle" or None,
            "website": "url" or None,
            "blog": "url" or None,
            "podcast": "url" or None,
            "other_sources": ["identifier1", "identifier2"],
            "name_variations": ["name", "Name", "name parts"],
            "search_keywords": ["keyword1", "keyword2"]  # LLM-generated search terms
        }
    }
    """
    kol_file = project_root / "background" / "kol.md"
    
    if not kol_file.exists():
        logger.warning(f"KOL file not found: {kol_file}")
        return {}
    
    try:
        with open(kol_file, "r", encoding="utf-8") as f:
            kol_content = f.read()
        
        logger.info("Using LLM to intelligently parse KOL information from kol.md...")
        
        # Use LLM to extract structured information
        prompt = f"""请分析以下 KOL 信息文件，提取每个人的相关信息，并返回 JSON 格式。

要求：
1. 提取每个人的名字（完整名字）
2. 提取所有可用的信息源：
   - x_handle: X/Twitter 账号（格式如 @username，如果没有则为 null）
   - website: 个人网站 URL（如果没有则为 null）
   - blog: 博客地址 URL（如果没有则为 null）
   - podcast: 播客地址 URL（如果没有则为 null）
   - other_sources: 其他任何可用于搜索的标识符（如其他社交媒体账号、平台账号等，数组格式）
3. 为每个人生成名称变体（name_variations），包括：
   - 全名
   - 名字（如果有多个词）
   - 姓氏（如果有多个词）
   - 小写形式
   - 所有可能的变体
4. 为每个人生成推荐的搜索关键词（search_keywords），用于后续的网络搜索：
   - 优先使用 X handle（如果有）
   - 使用网站域名
   - 使用其他标识符
   - 生成 3-5 个最有效的搜索关键词

文件内容：
{kol_content}

请返回一个 JSON 对象，格式如下（严格按照此格式）：
{{
  "KOL Name 1": {{
    "x_handle": "@handle 或 null",
    "website": "url 或 null",
    "blog": "url 或 null",
    "podcast": "url 或 null",
    "other_sources": ["其他标识符1", "其他标识符2"],
    "name_variations": ["全名", "名字", "姓氏", "小写形式等"],
    "search_keywords": ["推荐的搜索关键词1", "推荐的搜索关键词2", "推荐的搜索关键词3"]
  }},
  "KOL Name 2": {{
    ...
  }}
}}

重要提示：
- 只返回 JSON 对象，不要包含任何解释文字、markdown 代码块标记等
- 如果某个字段没有信息，使用 null（不是字符串 "null"）
- name_variations 应该包含所有可能的名称变体，用于匹配搜索方向
- search_keywords 应该是最有效的搜索关键词，优先使用 X handle、网站域名等
- 确保 JSON 格式完全正确，可以直接被 json.loads() 解析
"""
        
        response = client.chat.completions.create(
            model="supermind-agent-v1",
            messages=[
                {"role": "system", "content": "你是一个信息提取专家，擅长从非结构化文本中提取结构化信息。你必须只返回有效的 JSON 对象，不要包含任何解释文字、markdown 代码块标记或其他内容。确保 JSON 格式完全正确。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=2000,
            response_format={"type": "json_object"}  # Request JSON format if supported
        )
        
        result_text = response.choices[0].message.content.strip()
        
        # Extract JSON from response
        try:
            # Remove markdown code blocks if present
            if "```json" in result_text:
                result_text = result_text.split("```json")[1].split("```")[0].strip()
            elif "```" in result_text:
                result_text = result_text.split("```")[1].split("```")[0].strip()
            
            kol_info = json.loads(result_text)
            logger.info(f"✅ LLM successfully parsed {len(kol_info)} KOLs from kol.md")
            
            # Log parsed information for debugging
            for name, data in kol_info.items():
                sources = []
                if data.get("x_handle"):
                    sources.append(f"X: {data['x_handle']}")
                if data.get("website"):
                    sources.append(f"Website: {data['website']}")
                if data.get("blog"):
                    sources.append(f"Blog: {data['blog']}")
                if data.get("podcast"):
                    sources.append(f"Podcast: {data['podcast']}")
                if data.get("other_sources"):
                    sources.append(f"Other: {len(data['other_sources'])} items")
                
                logger.info(f"  📌 {name}: {', '.join(sources) if sources else 'no sources'}")
                if data.get("search_keywords"):
                    logger.debug(f"     Search keywords: {', '.join(data['search_keywords'][:3])}")
            
            return kol_info
            
        except json.JSONDecodeError as e:
            logger.error(f"❌ Failed to parse LLM response as JSON: {str(e)}")
            logger.error(f"Response text (first 500 chars): {result_text[:500]}")
            # Fallback to empty dict
            return {}
        
    except Exception as e:
        logger.error(f"❌ Error parsing KOL file with LLM: {str(e)}", exc_info=True)
        return {}


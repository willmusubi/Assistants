import os
import json
import logging
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv
import aiohttp

load_dotenv()

logger = logging.getLogger(__name__)

async def perform_deep_dive_scan(broad_scan_report):
    """
    Phase 2: Deep Dive Scan
    For each direction from broad scan:
    1. Search for relevant URLs/articles
    2. Extract content from URLs
    3. Analyze strategic importance based on internal context
    """
    try:
        # Read background content for internal context
        # Use absolute path relative to project root
        project_root = Path(__file__).parent.parent.parent
        background_dir = project_root / "background"
        background_content = ""
        
        if background_dir.exists():
            md_files = list(background_dir.glob("*.md"))
            for md_file in md_files:
                try:
                    with open(md_file, "r", encoding="utf-8") as f:
                        background_content += f"\n\n=== File: {md_file.name} ===\n{f.read()}\n"
                except Exception as e:
                    logger.warning(f"Error reading {md_file}: {str(e)}")
        
        # Initialize OpenAI client
        api_key = os.getenv("SUPER_MIND_API_KEY")
        if not api_key:
            raise ValueError("SUPER_MIND_API_KEY not found in environment variables")
        
        client = OpenAI(
            api_key=api_key,
            base_url="https://space.ai-builders.com/backend/v1"
        )
        
        deep_dive_report = []
        
        # Process each direction from broad scan
        for idx, direction in enumerate(broad_scan_report, 1):
            try:
                logger.info(f"Processing direction {idx}/{len(broad_scan_report)}: {direction[:50]}...")
                
                # Step 1: Search for relevant URLs using the search API
                search_url = "https://space.ai-builders.com/backend/v1/search/"
                headers = {
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                }
                
                search_payload = {
                    "keywords": [direction],
                    "max_results": 3  # Get top 3 results per direction
                }
                
                async with aiohttp.ClientSession() as session:
                    async with session.post(search_url, json=search_payload, headers=headers) as search_response:
                        if search_response.status != 200:
                            error_text = await search_response.text()
                            logger.warning(f"Search API returned {search_response.status}: {error_text}")
                            # Continue with next direction
                            continue
                        
                        search_data = await search_response.json()
                        
                        # Extract URLs from search results
                        urls_to_analyze = []
                        if "queries" in search_data and len(search_data["queries"]) > 0:
                            query_result = search_data["queries"][0]
                            if "response" in query_result and "results" in query_result["response"]:
                                for result in query_result["response"]["results"][:3]:  # Top 3 results
                                    if "url" in result:
                                        urls_to_analyze.append({
                                            "url": result["url"],
                                            "title": result.get("title", ""),
                                            "content": result.get("content", "")
                                        })
                
                # Step 2: Analyze each URL/article
                for url_info in urls_to_analyze:
                    try:
                        url = url_info["url"]
                        article_title = url_info.get("title", "")
                        article_content = url_info.get("content", "")
                        
                        # If content is not available from search, try to fetch it
                        if not article_content:
                            logger.info(f"Fetching content from URL: {url}")
                            try:
                                async with aiohttp.ClientSession() as session:
                                    async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as fetch_response:
                                        if fetch_response.status == 200:
                                            article_content = await fetch_response.text()
                                            # Limit content length to avoid token limits
                                            article_content = article_content[:5000]
                            except Exception as e:
                                logger.warning(f"Could not fetch content from {url}: {str(e)}")
                                article_content = f"Content unavailable for {url}"
                        
                        # Step 3: Analyze strategic importance
                        analysis_prompt = f"""基于内部上下文（来自 background 文件夹的内容），评估外部信息（从文章 URL 中提取的内容）的战略重要性。

请返回一个 JSON 对象，字段包括：
- importance: 重要性（High/Medium/Low）
- summary: 一句话总结
- reasoning: 重要性判断的原因

内部上下文：
{background_content}

外部信息：
标题: {article_title}
URL: {url}
内容: {article_content[:3000]}

请只返回 JSON 对象，不要包含其他文字。"""
                        
                        logger.info(f"Analyzing strategic importance for: {url}")
                        
                        analysis_response = client.chat.completions.create(
                            model="supermind-agent-v1",
                            messages=[
                                {"role": "system", "content": "你是一个战略信息分析专家，擅长评估信息的重要性。请只返回有效的 JSON 对象。"},
                                {"role": "user", "content": analysis_prompt}
                            ],
                            temperature=0.5,
                            max_tokens=500
                        )
                        
                        analysis_text = analysis_response.choices[0].message.content.strip()
                        
                        # Try to parse JSON from response
                        try:
                            # Extract JSON if wrapped in markdown code blocks
                            if "```json" in analysis_text:
                                analysis_text = analysis_text.split("```json")[1].split("```")[0].strip()
                            elif "```" in analysis_text:
                                analysis_text = analysis_text.split("```")[1].split("```")[0].strip()
                            
                            analysis_json = json.loads(analysis_text)
                            
                            # Ensure required fields
                            result = {
                                "url": url,
                                "title": article_title,
                                "direction": direction,
                                "importance": analysis_json.get("importance", "Medium"),
                                "summary": analysis_json.get("summary", ""),
                                "reasoning": analysis_json.get("reasoning", "")
                            }
                            
                            deep_dive_report.append(result)
                            logger.info(f"Analysis completed for {url}: {result['importance']}")
                            
                        except json.JSONDecodeError as e:
                            logger.warning(f"Could not parse JSON from analysis response: {str(e)}")
                            # Fallback: create a structured result from text
                            deep_dive_report.append({
                                "url": url,
                                "title": article_title,
                                "direction": direction,
                                "importance": "Medium",
                                "summary": analysis_text[:200],
                                "reasoning": analysis_text
                            })
                    
                    except Exception as e:
                        logger.error(f"Error analyzing URL {url_info.get('url', 'unknown')}: {str(e)}")
                        continue
                
            except Exception as e:
                logger.error(f"Error processing direction '{direction}': {str(e)}")
                continue
        
        logger.info(f"Deep dive scan completed. Total items analyzed: {len(deep_dive_report)}")
        return deep_dive_report
        
    except Exception as e:
        logger.error(f"Error in deep dive scan: {str(e)}", exc_info=True)
        raise


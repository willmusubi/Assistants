import os
import json
import logging
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv
import aiohttp
from app.services.kol_parser import parse_kol_info_with_llm

load_dotenv()

logger = logging.getLogger(__name__)

# LLM-based KOL parser is now in kol_parser.py module

def parse_kol_info_from_markdown(project_root: Path) -> dict:
    """
    Parse KOL information from background/kol.md file dynamically.
    Returns a dictionary mapping KOL names to their information sources.
    
    Expected format in kol.md (all fields are optional):
    1. KOL Name
       - x handle: @handle (optional)
       - website: https://example.com (optional)
       - blog: https://blog.example.com (optional)
       - podcast: https://podcast.example.com (optional)
       - other: any other searchable identifier (optional)
    
    Example:
    1. Naval Ravikant
       - x handle: @naval
       - website: https://nav.al
    2. Some Author
       - website: https://author.com
       - blog: https://blog.author.com
       (no X handle)
    
    Returns: {
        "KOL Name": {
            "x_handle": "@handle" or None,
            "website": "url" or None,
            "blog": "url" or None,
            "podcast": "url" or None,
            "other": ["identifier1", "identifier2"],
            "name_variations": ["name", "Name", "name parts"]
        }
    }
    """
    kol_info = {}
    kol_file = project_root / "background" / "kol.md"
    
    if not kol_file.exists():
        logger.warning(f"KOL file not found: {kol_file}")
        return kol_info
    
    try:
        with open(kol_file, "r", encoding="utf-8") as f:
            content = f.read()
        
        lines = content.split("\n")
        current_kol_name = None
        current_kol_data = {}
        
        for i, line in enumerate(lines):
            original_line = line
            line = line.strip()
            
            # Skip empty lines and comments
            if not line or line.startswith("#"):
                continue
            
            # Check if line starts with a number (KOL name line)
            if line and (line[0].isdigit() or line.startswith("数字")):
                # Save previous KOL if exists
                if current_kol_name and current_kol_data:
                    kol_info[current_kol_name] = current_kol_data
                    logger.info(f"Parsed KOL: {current_kol_name} - {len([v for v in current_kol_data.values() if v])} info sources")
                
                # Start new KOL
                parts = line.split(".", 1)
                if len(parts) > 1:
                    current_kol_name = parts[1].strip()
                    if current_kol_name:
                        current_kol_data = {
                            "x_handle": None,
                            "website": None,
                            "blog": None,
                            "podcast": None,
                            "other": [],
                            "name_variations": []
                        }
                        # Generate name variations
                        name_parts = current_kol_name.split()
                        current_kol_data["name_variations"] = [
                            current_kol_name,
                            current_kol_name.lower()
                        ]
                        if len(name_parts) > 1:
                            current_kol_data["name_variations"].extend([
                                name_parts[0],
                                name_parts[-1],
                                name_parts[0].lower(),
                                name_parts[-1].lower()
                            ])
                        else:
                            current_kol_data["name_variations"].append(name_parts[0].lower() if name_parts else current_kol_name.lower())
                        logger.debug(f"Found KOL name: {current_kol_name}")
            
            # Parse information fields
            elif current_kol_name and current_kol_data and line.startswith("-"):
                line_lower = line.lower()
                
                # X handle
                if "x handle" in line_lower or ("handle" in line_lower and "@" in line):
                    if "@" in line:
                        at_index = line.find("@")
                        if at_index >= 0:
                            handle_part = line[at_index:].split()[0] if at_index < len(line) else ""
                            handle = handle_part.rstrip(".,;:") if handle_part else None
                            if handle and handle.startswith("@"):
                                current_kol_data["x_handle"] = handle
                
                # Website
                elif "website" in line_lower or "site" in line_lower:
                    # Extract URL
                    url = _extract_url_from_line(line)
                    if url:
                        current_kol_data["website"] = url
                
                # Blog
                elif "blog" in line_lower:
                    url = _extract_url_from_line(line)
                    if url:
                        current_kol_data["blog"] = url
                
                # Podcast
                elif "podcast" in line_lower:
                    url = _extract_url_from_line(line)
                    if url:
                        current_kol_data["podcast"] = url
                
                # Other (catch-all for any other identifier)
                elif ":" in line:
                    parts = line.split(":", 1)
                    if len(parts) > 1:
                        value = parts[1].strip().rstrip(".,;")
                        if value:
                            current_kol_data["other"].append(value)
        
        # Save last KOL
        if current_kol_name and current_kol_data:
            kol_info[current_kol_name] = current_kol_data
            logger.info(f"Parsed KOL: {current_kol_name} - {len([v for v in current_kol_data.values() if v and v != []])} info sources")
        
        logger.info(f"Successfully parsed {len(kol_info)} KOLs from kol.md")
        
    except Exception as e:
        logger.error(f"Error parsing KOL file: {str(e)}", exc_info=True)
    
    return kol_info

def _extract_url_from_line(line: str) -> str:
    """Extract URL from a line, supporting http://, https://, or domain-like patterns."""
    import re
    # Look for URLs
    url_pattern = r'https?://[^\s,;)]+'
    match = re.search(url_pattern, line)
    if match:
        return match.group(0).rstrip(".,;:)")
    # Also check for domain-like patterns (e.g., "example.com")
    domain_pattern = r'[a-zA-Z0-9][a-zA-Z0-9-]*[a-zA-Z0-9]*\.[a-zA-Z]{2,}'
    match = re.search(domain_pattern, line)
    if match:
        domain = match.group(0)
        # Assume https if no protocol
        return f"https://{domain}"
    return None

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
        
        # Initialize OpenAI client first (needed for LLM parsing)
        api_key = os.getenv("SUPER_MIND_API_KEY")
        if not api_key:
            raise ValueError("SUPER_MIND_API_KEY not found in environment variables")
        
        client = OpenAI(
            api_key=api_key,
            base_url="https://space.ai-builders.com/backend/v1"
        )
        
        # Use LLM to intelligently parse KOL information from kol.md file
        # This approach is more flexible and can handle various formats
        kol_info = await parse_kol_info_with_llm(project_root, client)
        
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
                
                # Optimize search keywords based on available KOL information sources
                search_keywords = [direction]
                
                # Check if this direction relates to any KOL and add relevant searches
                for kol_name, kol_data in kol_info.items():
                    # Check if KOL name or any variation is mentioned in the direction
                    kol_mentioned = False
                    for variation in kol_data.get("name_variations", [kol_name]):
                        if variation.lower() in direction.lower():
                            kol_mentioned = True
                            break
                    
                    if kol_mentioned:
                        # Use LLM-generated search keywords (if available) - this is the smart approach!
                        llm_keywords = kol_data.get("search_keywords", [])
                        if llm_keywords:
                            # Use LLM-generated keywords (top 3-5)
                            search_keywords.extend(llm_keywords[:5])
                            logger.info(f"✅ Using LLM-generated keywords for {kol_name}: {llm_keywords[:3]}")
                        else:
                            # Fallback: generate keywords from available sources
                            if kol_data.get("x_handle"):
                                handle = kol_data["x_handle"]
                                search_keywords.append(f"{handle} twitter")
                                search_keywords.append(f"{handle} x.com")
                            
                            if kol_data.get("website"):
                                website = kol_data["website"]
                                domain = website.replace("https://", "").replace("http://", "").split("/")[0]
                                search_keywords.append(f"{kol_name} {domain}")
                            
                            if kol_data.get("blog"):
                                blog = kol_data["blog"]
                                domain = blog.replace("https://", "").replace("http://", "").split("/")[0]
                                search_keywords.append(f"{kol_name} blog {domain}")
                            
                            # Other sources
                            for other_id in kol_data.get("other_sources", []):
                                if other_id:
                                    search_keywords.append(f"{kol_name} {other_id}")
                            
                            logger.info(f"Added fallback keywords for KOL: {kol_name}")
                        
                        break  # Only process first matching KOL to avoid too many keywords
                
                search_payload = {
                    "keywords": search_keywords[:3],  # Limit to 3 keywords to avoid too many requests
                    "max_results": 5  # Get more results for X content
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
                        # Process all query results (multiple keywords may return multiple queries)
                        if "queries" in search_data:
                            for query_result in search_data["queries"]:
                                if "response" in query_result and "results" in query_result["response"]:
                                    for result in query_result["response"]["results"]:
                                        if "url" in result:
                                            url = result["url"]
                                            # Prioritize X/Twitter URLs
                                            is_x_content = "x.com" in url or "twitter.com" in url
                                            urls_to_analyze.append({
                                                "url": url,
                                                "title": result.get("title", ""),
                                                "content": result.get("content", ""),
                                                "is_x_content": is_x_content
                                            })
                        
                        # Sort to prioritize X content, then limit to top results
                        urls_to_analyze.sort(key=lambda x: (not x.get("is_x_content", False), x.get("url", "")))
                        urls_to_analyze = urls_to_analyze[:5]  # Top 5 results
                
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


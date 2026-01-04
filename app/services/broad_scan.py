import os
import logging
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

async def perform_broad_scan():
    """
    Phase 1: Broad Scan
    Read all .md files from background folder and use AI to identify
    3-5 relevant search directions/areas.
    """
    try:
        # Read all markdown files from background folder
        # Use absolute path relative to project root
        project_root = Path(__file__).parent.parent.parent
        background_dir = project_root / "background"
        background_content = ""
        
        if not background_dir.exists():
            raise FileNotFoundError(f"Background directory '{background_dir}' not found")
        
        md_files = list(background_dir.glob("*.md"))
        if not md_files:
            raise ValueError(f"No .md files found in '{background_dir}' directory")
        
        logger.info(f"Reading {len(md_files)} markdown files from background folder...")
        
        for md_file in md_files:
            try:
                with open(md_file, "r", encoding="utf-8") as f:
                    content = f.read()
                    background_content += f"\n\n=== File: {md_file.name} ===\n{content}\n"
                    logger.info(f"Read file: {md_file.name}")
            except Exception as e:
                logger.warning(f"Error reading {md_file}: {str(e)}")
                continue
        
        if not background_content.strip():
            raise ValueError("No content found in background files")
        
        # Initialize OpenAI client
        api_key = os.getenv("SUPER_MIND_API_KEY")
        if not api_key:
            raise ValueError("SUPER_MIND_API_KEY not found in environment variables")
        
        client = OpenAI(
            api_key=api_key,
            base_url="https://space.ai-builders.com/backend/v1"
        )
        
        # Prepare prompt
        prompt = f"""基于以下战略背景（见下文），列出 3-5 个适合做广泛新闻搜索的相关方向/领域。

请以列表形式返回，每个方向/领域一行，格式清晰。

战略背景：
{background_content}
"""
        
        logger.info("Calling AI for broad scan analysis...")
        
        # Call AI API
        response = client.chat.completions.create(
            model="supermind-agent-v1",
            messages=[
                {"role": "system", "content": "你是一个战略信息分析专家，擅长从背景材料中识别关键搜索方向。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=500
        )
        
        result_text = response.choices[0].message.content.strip()
        logger.info(f"AI response received: {len(result_text)} characters")
        
        # Parse the result into a list
        # Split by newlines and clean up
        directions = [line.strip() for line in result_text.split("\n") if line.strip()]
        # Remove list markers if present (e.g., "1. ", "- ", "* ")
        directions = [d.lstrip("1234567890.-* ").strip() for d in directions if d.strip()]
        
        # Filter out empty strings and ensure we have 3-5 items
        directions = [d for d in directions if d]
        
        if not directions:
            # If parsing failed, return the raw text as a single item
            logger.warning("Could not parse directions, returning raw text")
            directions = [result_text]
        
        logger.info(f"Parsed {len(directions)} search directions")
        
        return directions
        
    except Exception as e:
        logger.error(f"Error in broad scan: {str(e)}", exc_info=True)
        raise


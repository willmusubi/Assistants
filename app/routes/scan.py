import logging
from fastapi import APIRouter, HTTPException
from app.services.broad_scan import perform_broad_scan
from app.services.deep_dive_scan import perform_deep_dive_scan

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/run-scan")
async def run_scan():
    """
    Execute two-phase scan:
    1. Broad Scan: Analyze background files and identify relevant search directions
    2. Deep Dive Scan: Search for URLs and analyze their strategic importance
    """
    try:
        logger.info("Starting two-phase scan...")
        
        # Phase 1: Broad Scan
        logger.info("Phase 1: Performing broad scan...")
        broad_scan_report = await perform_broad_scan()
        logger.info(f"Broad scan completed. Found {len(broad_scan_report)} directions/areas.")
        
        # Phase 2: Deep Dive Scan
        logger.info("Phase 2: Performing deep dive scan...")
        deep_dive_report = await perform_deep_dive_scan(broad_scan_report)
        logger.info(f"Deep dive scan completed. Analyzed {len(deep_dive_report)} items.")
        
        return {
            "Broad Scan Report": broad_scan_report,
            "Deep Dive Report": deep_dive_report
        }
    except Exception as e:
        logger.error(f"Error during scan: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Scan failed: {str(e)}")


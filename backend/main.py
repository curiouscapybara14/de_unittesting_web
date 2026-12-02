# ============================================================================
# DE TEST FRAMEWORK - WEB BACKEND (PHASE 2 - INTEGRATED)
# Connects to actual unit_test_framework for real test execution
# ============================================================================

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
import uuid
import asyncio
import tempfile
from pathlib import Path
import json
from datetime import datetime
import logging
import shutil
import yaml
import sys
import traceback

# ============================================================================
# ADD FRAMEWORK PATH
# ============================================================================

# Add the actual framework to path
FRAMEWORK_PATH = Path("/Users/nicole/Downloads/repo")
if FRAMEWORK_PATH.exists():
    sys.path.insert(0, str(FRAMEWORK_PATH))
    print(f"✓ Framework path added: {FRAMEWORK_PATH}")
else:
    print(f"⚠ Framework path not found: {FRAMEWORK_PATH}")

# Try importing framework components
try:
    from unit_test_framework.pipeline import JobManager
    from unit_test_framework.utils import ReadManager
    from unit_test_framework.config import JobConfig
    from unit_test_framework.utils.process.setup_logger import LogFile
    FRAMEWORK_AVAILABLE = True
    print("✓ Framework imports successful")
except ImportError as e:
    FRAMEWORK_AVAILABLE = False
    print(f"⚠ Framework import failed: {e}")

# ============================================================================
# LOGGING SETUP
# ============================================================================

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================================
# FASTAPI APP
# ============================================================================

app = FastAPI(
    title="DE Test Framework",
    description="Upload CSV files and run data engineering tests",
    version="2.0.0-Phase2"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# DIRECTORIES
# ============================================================================

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

RESULTS_DIR = Path("results")
RESULTS_DIR.mkdir(exist_ok=True)

# YAML config directory
YAML_CONFIG_DIR = Path("/Users/nicole/Downloads/repo/unit_test_framework/resource/config")

logger.info(f"YAML Config Directory: {YAML_CONFIG_DIR}")
logger.info(f"Framework Available: {FRAMEWORK_AVAILABLE}")

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def find_all_yaml_configs():
    """Auto-discover all YAML test configs"""
    configs = []
    
    try:
        if not YAML_CONFIG_DIR.exists():
            logger.warning(f"Config dir not found: {YAML_CONFIG_DIR}")
            return configs
        
        # Find all YAML files
        for yaml_file in YAML_CONFIG_DIR.rglob("*.yaml"):
            try:
                with open(yaml_file, 'r', encoding='utf-8') as f:
                    yaml_data = yaml.safe_load(f)
                
                if yaml_data:
                    config_name = yaml_file.stem
                    test_type = yaml_data.get('unit_test_type', 'unknown').upper()
                    report_name = yaml_data.get('report_name', config_name)
                    
                    configs.append({
                        'id': config_name,
                        'name': report_name,
                        'type': test_type,
                        'path': str(yaml_file),
                        'filename': yaml_file.name
                    })
                    
                    logger.info(f"Found config: {config_name} ({test_type})")
            
            except Exception as e:
                logger.error(f"Error reading {yaml_file}: {str(e)}")
                continue
        
        configs.sort(key=lambda x: x['name'])
        logger.info(f"Found {len(configs)} total configs")
        
    except Exception as e:
        logger.error(f"Error scanning configs: {str(e)}")
    
    return configs


async def run_test_async(execution_id: str, source_file: str, config_name: str, config_path: str):
    """
    Run test in background using actual framework (Phase 2)
    """
    try:
        logger.info(f"[{execution_id}] Starting test: {config_name}")
        
        result_file = RESULTS_DIR / f"{execution_id}_results.json"
        
        if not FRAMEWORK_AVAILABLE:
            logger.error(f"[{execution_id}] Framework not available")
            raise Exception("Framework not available. Check imports.")
        
        # =====================================================================
        # PHASE 2: ACTUAL FRAMEWORK EXECUTION
        # =====================================================================
        
        try:
            # Create logger for this test
            test_logger = LogFile(
                name=f"Test_{execution_id}",
                log_dir=RESULTS_DIR,
                job_name=config_name
            ).get_logger()
            
            # Read YAML configuration
            logger.info(f"[{execution_id}] Reading config: {config_path}")
            yaml_config = ReadManager(
                logger=test_logger,
                read_type="yaml"
            ).manage(file_path=Path(config_path))
            
            logger.info(f"[{execution_id}] Config loaded: {yaml_config.get('report_name')}")
            
            # Execute using JobManager
            logger.info(f"[{execution_id}] Executing JobManager")
            job_manager = JobManager(logger=test_logger)
            job_manager.manage(yaml_config=yaml_config)
            
            logger.info(f"[{execution_id}] Test execution completed")
            
            # Store success result
            results = {
                "execution_id": execution_id,
                "status": "completed",
                "source_file": source_file,
                "config_name": config_name,
                "config_path": config_path,
                "timestamp": datetime.now().isoformat(),
                "files": {
                    "csv": f"{execution_id}_output.csv",
                    "pdf": f"{execution_id}_report.pdf"
                },
                "message": "Test completed successfully",
                "framework": "Phase 2 - Integrated"
            }
            
            with open(result_file, "w") as f:
                json.dump(results, f, indent=2)
            
            logger.info(f"[{execution_id}] Results saved")
        
        except Exception as framework_error:
            logger.error(f"[{execution_id}] Framework execution error: {str(framework_error)}")
            logger.error(traceback.format_exc())
            
            # Store error result
            results = {
                "execution_id": execution_id,
                "status": "error",
                "source_file": source_file,
                "config_name": config_name,
                "timestamp": datetime.now().isoformat(),
                "error": str(framework_error),
                "traceback": traceback.format_exc()
            }
            
            with open(result_file, "w") as f:
                json.dump(results, f, indent=2)
            
            raise
    
    except Exception as e:
        logger.error(f"[{execution_id}] Test failed: {str(e)}")


# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.get("/")
async def root():
    """Health check"""
    return {
        "status": "online",
        "service": "DE Test Framework",
        "version": "2.0.0-Phase2",
        "phase": "Integration",
        "framework_available": FRAMEWORK_AVAILABLE,
        "features": ["Auto YAML discovery", "Real test execution", "Download results"]
    }


@app.get("/api/health")
async def health():
    """API health check"""
    return {
        "status": "healthy",
        "framework_available": FRAMEWORK_AVAILABLE
    }


@app.get("/api/configs")
async def get_available_configs():
    """Get all available test configurations"""
    try:
        configs = find_all_yaml_configs()
        
        return {
            "status": "success",
            "count": len(configs),
            "configs": configs,
            "framework_available": FRAMEWORK_AVAILABLE
        }
    
    except Exception as e:
        logger.error(f"Error getting configs: {str(e)}")
        return {
            "status": "error",
            "message": str(e),
            "configs": []
        }


@app.post("/api/upload")
async def upload_file(
    sourceFile: UploadFile = File(...),
    configId: str = ""
):
    """Upload source CSV file and run test"""
    try:
        execution_id = str(uuid.uuid4())[:8]
        
        # Create session directory
        session_dir = UPLOAD_DIR / execution_id
        session_dir.mkdir(exist_ok=True)
        
        # Save uploaded file
        source_path = session_dir / sourceFile.filename
        content = await sourceFile.read()
        
        with open(source_path, "wb") as f:
            f.write(content)
        
        logger.info(f"[{execution_id}] Received file: {sourceFile.filename}")
        
        # Find config path
        all_configs = find_all_yaml_configs()
        config_path = None
        
        for cfg in all_configs:
            if cfg['id'] == configId:
                config_path = cfg['path']
                break
        
        if not config_path:
            raise ValueError(f"Configuration not found: {configId}")
        
        # Store metadata
        metadata = {
            "execution_id": execution_id,
            "source_file": sourceFile.filename,
            "config_id": configId,
            "config_path": config_path,
            "upload_time": datetime.now().isoformat(),
            "file_size": len(content)
        }
        
        metadata_path = session_dir / "metadata.json"
        with open(metadata_path, "w") as f:
            json.dump(metadata, f, indent=2)
        
        # Start test in background
        asyncio.create_task(run_test_async(
            execution_id,
            sourceFile.filename,
            configId,
            config_path
        ))
        
        return {
            "status": "success",
            "execution_id": execution_id,
            "message": "Test started",
            "file": sourceFile.filename,
            "config": configId
        }
    
    except Exception as e:
        logger.error(f"Upload error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/status/{execution_id}")
async def get_status(execution_id: str):
    """Check execution status"""
    try:
        result_file = RESULTS_DIR / f"{execution_id}_results.json"
        
        if result_file.exists():
            with open(result_file, "r") as f:
                results = json.load(f)
            return results
        
        return {
            "execution_id": execution_id,
            "status": "processing",
            "progress": 50,
            "message": "Test in progress"
        }
    
    except Exception as e:
        logger.error(f"Status error: {str(e)}")
        return {
            "execution_id": execution_id,
            "status": "error",
            "message": str(e)
        }


@app.get("/api/results/{execution_id}")
async def get_results(execution_id: str):
    """Get test results"""
    try:
        result_file = RESULTS_DIR / f"{execution_id}_results.json"
        
        if not result_file.exists():
            raise HTTPException(status_code=404, detail="Results not found")
        
        with open(result_file, "r") as f:
            results = json.load(f)
        
        return results
    
    except Exception as e:
        logger.error(f"Results error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/download/{execution_id}/{file_type}")
async def download_file(execution_id: str, file_type: str):
    """Download generated files"""
    try:
        if file_type == "csv":
            file_path = RESULTS_DIR / f"{execution_id}_output.csv"
            filename = f"output_{execution_id}.csv"
            media_type = "text/csv"
        elif file_type == "pdf":
            file_path = RESULTS_DIR / f"{execution_id}_report.pdf"
            filename = f"report_{execution_id}.pdf"
            media_type = "application/pdf"
        else:
            raise HTTPException(status_code=400, detail="Invalid file type")
        
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found")
        
        logger.info(f"Downloading: {filename}")
        
        return FileResponse(
            path=file_path,
            filename=filename,
            media_type=media_type
        )
    
    except Exception as e:
        logger.error(f"Download error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# RUN SERVER
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    logger.info("Starting DE Test Framework Backend - Phase 2")
    logger.info(f"Framework Available: {FRAMEWORK_AVAILABLE}")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
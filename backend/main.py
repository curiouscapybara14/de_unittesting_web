# ============================================================================
# DE TEST FRAMEWORK - WEB BACKEND
# Automatically discovers YAML configs and processes uploaded files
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
    version="1.0.0"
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

# Path to framework YAML configs (adjust if needed)
YAML_CONFIG_DIR = Path("../unit_test_framework/resource/config")

# Fallback if path not found
if not YAML_CONFIG_DIR.exists():
    logger.warning(f"YAML config dir not found at {YAML_CONFIG_DIR}")
    YAML_CONFIG_DIR = Path("./config")  # Local fallback
    YAML_CONFIG_DIR.mkdir(exist_ok=True)

logger.info(f"YAML Config Directory: {YAML_CONFIG_DIR}")

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def find_all_yaml_configs():
    """
    Scan YAML config directory and return all test configurations.
    Automatically discovers ETL_1, ETL_2, ETL_4 configs.
    """
    configs = []
    
    try:
        if not YAML_CONFIG_DIR.exists():
            logger.warning(f"Config dir does not exist: {YAML_CONFIG_DIR}")
            return configs
        
        # Recursively find all YAML files
        for yaml_file in YAML_CONFIG_DIR.rglob("*.yaml"):
            try:
                # Read YAML to get metadata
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
        
        # Sort by name
        configs.sort(key=lambda x: x['name'])
        logger.info(f"Found {len(configs)} total configs")
        
    except Exception as e:
        logger.error(f"Error scanning configs: {str(e)}")
    
    return configs


async def run_test_async(execution_id: str, source_file: str, config_name: str, config_path: str):
    """
    Run test in background.
    In Phase 2, this will call real framework.
    For now, simulates execution.
    """
    try:
        logger.info(f"[{execution_id}] Starting test with config: {config_name}")
        
        # Simulate test execution steps
        steps = [
            ("Load Configuration", 2),
            ("Discover Source Files", 3),
            ("Validate Source Data", 10),
            ("Apply Transformations", 15),
            ("Generate Output", 8),
            ("Create PDF Report", 5),
        ]
        
        result_file = RESULTS_DIR / f"{execution_id}_results.json"
        
        for step_name, duration in steps:
            logger.info(f"[{execution_id}] {step_name}")
            await asyncio.sleep(0.5)  # Simulate work
        
        # Store result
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
            "message": "Test completed successfully"
        }
        
        with open(result_file, "w") as f:
            json.dump(results, f, indent=2)
        
        logger.info(f"[{execution_id}] Test completed")
        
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
        "version": "2.0.0",
        "features": ["Auto YAML discovery", "Real-time progress", "Download results"]
    }


@app.get("/api/health")
async def health():
    """API health check"""
    return {"status": "healthy"}


@app.get("/api/configs")
async def get_available_configs():
    """
    Get all available test configurations.
    Automatically scans YAML directory.
    """
    try:
        configs = find_all_yaml_configs()
        
        return {
            "status": "success",
            "count": len(configs),
            "configs": configs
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
    """
    Upload source CSV file and select configuration.
    """
    try:
        # Generate execution ID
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
        logger.info(f"[{execution_id}] File size: {len(content)} bytes")
        logger.info(f"[{execution_id}] Config: {configId}")
        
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
        
        # Still processing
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
    """Download generated files (CSV or PDF)"""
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
        
        # Create dummy files for now (will be real in Phase 2)
        if not file_path.exists():
            if file_type == "csv":
                file_path.write_text("column1,column2,column3\nvalue1,value2,value3\n")
            else:
                file_path.write_bytes(b"%PDF-1.4\nSample PDF content")
        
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
# SERVE FRONTEND
# ============================================================================

frontend_dist = Path("../frontend/dist")
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="static")


# ============================================================================
# RUN SERVER
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    logger.info("Starting DE Test Framework Backend")
    logger.info(f"Config directory: {YAML_CONFIG_DIR}")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
import uuid

from database.database import engine, get_db
from database.models import Base, Asset, Relationship
from sqlalchemy.orm import Session
import schemas

from fastapi import HTTPException
from ai_schemas import AnalyzeRequest
from ai.services import enrich_asset, assess_risk, generate_report,handle_query_mode

# Creating tables in the database
Base.metadata.create_all(bind=engine)

app = FastAPI(title="DarkAtlas Asset Management API - AI Track")

# Bulk import assets into the database, updating existing ones and creating relationships
@app.post("/import", summary="Bulk Import Assets")
def import_assets(assets_in: List[schemas.AssetCreate], db: Session = Depends(get_db)):
    # First Pass: Inserting or Updating Assets (Idempotency)
    for item in assets_in:
        existing_asset = db.query(Asset).filter(Asset.id == item.id).first()
        
        if existing_asset:
            # If it exists: we update the time of the last appearance, and merge the tag and meta data
            existing_asset.last_seen = datetime.utcnow()
            # Merge tags without duplicates
            existing_asset.tags = list(set(existing_asset.tags + item.tags))
            # Merging metadata
            existing_asset.metadata_.update(item.metadata)
        else:
            # If it does not exist, we add it as a new asset
            new_asset = Asset(
                id=item.id,
                type=item.type,
                value=item.value,
                status=item.status,
                source=item.source,
                tags=item.tags,
                metadata_=item.metadata
            )
            db.add(new_asset)
            
    db.commit()

    # Round Two: Creating Relationships
    for item in assets_in:
        if item.parent:
            # Make sure the link doesn't already exist before creating it.
            rel_exists = db.query(Relationship).filter_by(
                source_asset_id=item.id, target_asset_id=item.parent, rel_type="parent"
            ).first()
            if not rel_exists:
                db.add(Relationship(id=str(uuid.uuid4()), source_asset_id=item.id, target_asset_id=item.parent, rel_type="parent"))
                
        if item.covers:
            rel_exists = db.query(Relationship).filter_by(
                source_asset_id=item.id, target_asset_id=item.covers, rel_type="covers"
            ).first()
            if not rel_exists:
                db.add(Relationship(id=str(uuid.uuid4()), source_asset_id=item.id, target_asset_id=item.covers, rel_type="covers"))

    db.commit()
    return {"message": f"Successfully imported or updated {len(assets_in)} assets."}

# Route the request to the correct AI service based on the selected mode (enrich, risk, report, query)
@app.post("/analyze")
def analyze(request: AnalyzeRequest, db: Session = Depends(get_db)):
    try:
        if request.mode == "enrich":
            if not request.asset:
                raise HTTPException(status_code=400, detail="asset is required for enrich mode")
            return enrich_asset(request.asset)

        elif request.mode == "risk":
            if not request.asset and not request.assets:
                raise HTTPException(status_code=400, detail="asset or assets is required for risk mode")
            return assess_risk(asset=request.asset, assets=request.assets)

        elif request.mode == "report":
            if not request.asset and not request.assets:
                raise HTTPException(status_code=400, detail="asset or assets is required for report mode")
            return generate_report(asset=request.asset, assets=request.assets)

        elif request.mode == "query":
            if not request.question:
                raise HTTPException(status_code=400, detail="question is required for query mode")
            results = handle_query_mode(db, request.question)
            return {"results": results}

        else:
            raise HTTPException(status_code=400, detail="invalid mode")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analyze failed: {str(e)}")
-- reference_schema.sql
-- Reconstructed VCdb/PCdb/Qdb subset for demonstration.
-- Column names and types should be validated against the official AutoCare
-- release before production use.

-- VCdb: vehicle universe tables

CREATE TABLE BaseVehicle (
    BaseVehicleID   INTEGER PRIMARY KEY,
    MakeID          INTEGER NOT NULL,
    ModelID         INTEGER NOT NULL,
    YearID          INTEGER NOT NULL
);

CREATE TABLE EngineBase (
    EngineBaseID    INTEGER PRIMARY KEY,
    Liter           NUMERIC(4,1),
    CC              INTEGER,
    CID             INTEGER,
    Cylinders       INTEGER,
    BlockType       VARCHAR(4),
    EngBoreIn       NUMERIC(5,3),
    EngBoreMetric   NUMERIC(5,2),
    EngStrokeIn     NUMERIC(5,3),
    EngStrokeMetric NUMERIC(5,2)
);

CREATE TABLE DriveType (
    DriveTypeID     INTEGER PRIMARY KEY,
    DriveTypeName   VARCHAR(64) NOT NULL
);

CREATE TABLE SubModel (
    SubModelID      INTEGER PRIMARY KEY,
    SubModelName    VARCHAR(64) NOT NULL
);

CREATE TABLE BodyType (
    BodyTypeID      INTEGER PRIMARY KEY,
    BodyTypeName    VARCHAR(64) NOT NULL
);

CREATE TABLE BrakeABS (
    BrakeABSID      INTEGER PRIMARY KEY,
    BrakeABSName    VARCHAR(64) NOT NULL
);

-- PCdb: part terminology

CREATE TABLE PartTerminology (
    PartTerminologyID   INTEGER PRIMARY KEY,
    PartTerminologyName VARCHAR(128) NOT NULL,
    CategoryID          INTEGER
);

-- Qdb: qualifier definitions

CREATE TABLE Qualifier (
    QualifierID     INTEGER PRIMARY KEY,
    QualifierText   TEXT NOT NULL
);

-- ACES application table (denormalized for querying)

CREATE TABLE ACESApplication (
    AppID               VARCHAR(32) PRIMARY KEY,
    BaseVehicleID       INTEGER NOT NULL REFERENCES BaseVehicle(BaseVehicleID),
    EngineBaseID        INTEGER REFERENCES EngineBase(EngineBaseID),
    DriveTypeID         INTEGER REFERENCES DriveType(DriveTypeID),
    SubModelID          INTEGER REFERENCES SubModel(SubModelID),
    BodyTypeID          INTEGER REFERENCES BodyType(BodyTypeID),
    BrakeABSID          INTEGER REFERENCES BrakeABS(BrakeABSID),
    PartTerminologyID   INTEGER NOT NULL REFERENCES PartTerminology(PartTerminologyID),
    PartNumber          VARCHAR(64) NOT NULL,
    PositionID          INTEGER,
    Qty                 INTEGER NOT NULL DEFAULT 1
);

CREATE INDEX idx_app_bv_ptype ON ACESApplication(BaseVehicleID, PartTerminologyID);

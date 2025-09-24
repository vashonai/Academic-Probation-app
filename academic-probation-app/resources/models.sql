CREATE TABLE IF NOT EXISTS Student (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50),
    email VARCHAR(100),
    school VARCHAR(50),
    programme VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS Module (
    module VARCHAR(50) PRIMARY KEY,
    credits INTEGER
);

CREATE TABLE IF NOT EXISTS ModuleDetails (
    module VARCHAR(50),
    year INTEGER,
    semester INTEGER,
    studentId INTEGER,
    gradePoints DECIMAL(10, 2),
    PRIMARY KEY (module, studentId, year, semester)
);
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE employees (
  emp_id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT,
  phone TEXT,
  department TEXT,
  manager TEXT
);

CREATE TABLE leave_balance (
  emp_id TEXT REFERENCES employees(emp_id),
  leave_type TEXT,
  days_total INT,
  days_used INT
);

CREATE TABLE tickets (
  id SERIAL PRIMARY KEY,
  emp_id TEXT,
  category TEXT,
  description TEXT,
  status TEXT DEFAULT 'open',
  created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE doc_chunks (
  id SERIAL PRIMARY KEY,
  source TEXT,
  heading TEXT,
  content TEXT,
  embedding vector(768)
);

INSERT INTO employees VALUES
 ('E101','Aarav Mehta','aarav.mehta@acme.test','9811100101','Engineering','E110'),
 ('E102','Priya Nair','priya.nair@acme.test','9811100102','HR','E110'),
 ('E103','Rohan Das','rohan.das@acme.test','9811100103','Finance','E111');

INSERT INTO leave_balance VALUES
 ('E101','casual',12,4),('E101','sick',10,1),
 ('E102','casual',12,7),('E102','sick',10,0),
 ('E103','casual',12,2),('E103','sick',10,3);

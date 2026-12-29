const http = require("node:http");
const { Pool } = require("pg");

// node-postgres reads PGHOST, PGUSER, PGPASSWORD and PGDATABASE
// from the environment. Compose sets them; "db" is the service name.
const pool = new Pool();

async function main() {
  // Fails straight away if the database is not ready yet.
  await pool.query(
    "CREATE TABLE IF NOT EXISTS visits (id serial PRIMARY KEY, at timestamptz NOT NULL DEFAULT now())"
  );
  console.log("Connected to the database");

  const server = http.createServer(async (req, res) => {
    if (req.url !== "/") {
      res.writeHead(404);
      return res.end();
    }
    const { rows } = await pool.query("INSERT INTO visits DEFAULT VALUES RETURNING id");
    res.writeHead(200, { "Content-Type": "text/plain" });
    res.end(`Visit number ${rows[0].id}\n`);
  });

  server.listen(3000, "0.0.0.0", () => console.log("Listening on port 3000"));

  process.on("SIGTERM", () => {
    server.close(() => pool.end().then(() => process.exit(0)));
  });
}

main().catch((err) => {
  console.error("Could not start:", err.message);
  process.exit(1);
});

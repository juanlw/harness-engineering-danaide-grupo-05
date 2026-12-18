/** Espera a que el front y la API respondan antes de correr las pruebas. */
async function waitFor(url: string, timeoutMs = 90_000) {
  const deadline = Date.now() + timeoutMs;
  let last = "";
  while (Date.now() < deadline) {
    try {
      const response = await fetch(url);
      if (response.status < 500) return;
      last = `status ${response.status}`;
    } catch (error) {
      last = String(error);
    }
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
  throw new Error(`${url} no respondió a tiempo (${last})`);
}

export default async function globalSetup() {
  const base = process.env.BASE_URL ?? "http://localhost:5173";
  await waitFor(base);
  await waitFor(`${base}/api/docs`);
}

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

function App() {
  return (
    <main>
      <h1>Funding Intelligence Platform</h1>
      <p>Esqueleto inicial. API: {API_URL}</p>
    </main>
  )
}

export default App

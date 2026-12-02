import { Link } from 'react-router-dom'
import '@fontsource-variable/bricolage-grotesque'
import './landing.css'

const REASONS = [
  'Aceita candidaturas de Moçambique',
  'Aberto a ONG e associações',
  'Sector: saúde e água',
]

const STEPS = [
  {
    title: 'Descreva a sua organização',
    text: 'País, tipo de organização e sectores em que trabalha. Leva dois minutos.',
  },
  {
    title: 'Veja o que se aplica a si',
    text: 'Cada oportunidade vem com uma pontuação e as razões: o que encaixa e o que deve confirmar.',
  },
  {
    title: 'Acompanhe as candidaturas',
    text: 'Guarde as que interessam e mova-as de “a preparar” até “submetida”, com a sua equipa.',
  },
]

const AUDIENCE = [
  'ONG e associações',
  'Cooperativas',
  'Pequenas e médias empresas',
  'Startups',
  'Universidades e centros de investigação',
  'Instituições públicas',
]

const FEATURES = [
  {
    title: 'Subvenções, crédito e investimento num só sítio',
    text: 'Um catálogo revisto de oportunidades abertas, com montantes, países elegíveis e prazos.',
  },
  {
    title: 'Recomendações que se explicam',
    text: 'Nada de caixas negras: vê porque cada oportunidade aparece e o que pode impedir a candidatura.',
  },
  {
    title: 'Prazos à vista',
    text: 'O painel mostra o que fecha nos próximos 30 dias, para não perder nenhuma data.',
  },
  {
    title: 'Trabalho em equipa',
    text: 'Convide colegas com um link pessoal. Cada pessoa tem o seu papel: dono, administrador ou membro.',
  },
  {
    title: 'Análise com inteligência artificial',
    text: 'Peça uma leitura do edital à luz do seu perfil: pontos fortes, lacunas e próximos passos.',
  },
  {
    title: 'Os seus dados ficam consigo',
    text: 'O perfil, o pipeline e as notas da sua organização só são vistos pela sua equipa.',
  },
]

function MatchSlip() {
  return (
    <figure className="lp-slip" aria-label="Exemplo de recomendação">
      <div className="lp-slip-head">
        <span className="lp-slip-score" aria-label="Pontuação 92 em 100">
          92
        </span>
        <div>
          <p className="lp-slip-title">Fundo de Saúde Comunitária</p>
          <p className="lp-slip-meta">Subvenção · 10 000 – 50 000 USD</p>
        </div>
      </div>
      <p className="lp-slip-why">Porque aparece aqui</p>
      <ul className="lp-slip-reasons">
        {REASONS.map((r, i) => (
          <li key={r} style={{ animationDelay: `${0.35 + i * 0.25}s` }}>
            {r}
          </li>
        ))}
      </ul>
      <div className="lp-slip-deadline">
        <span>Prazo 31 Mar</span>
        <strong>faltam 18 dias</strong>
      </div>
      <figcaption>Exemplo ilustrativo</figcaption>
    </figure>
  )
}

export function LandingPage() {
  return (
    <div className="lp">
      <header className="lp-top">
        <Link to="/" className="brand">
          Funding<span>Intelligence</span>
        </Link>
        <nav className="lp-top-actions" aria-label="Conta">
          <Link to="/login" className="lp-link">
            Entrar
          </Link>
          <Link to="/register" className="lp-btn lp-btn-small">
            Criar conta
          </Link>
        </nav>
      </header>

      <main>
        <section className="lp-hero">
          <div className="lp-hero-text">
            <h1>
              O financiamento certo para a sua organização, com os prazos à
              vista.
            </h1>
            <p className="lp-lead">
              Reunimos subvenções, crédito e investimento para organizações de
              Moçambique e dos países de língua portuguesa. Diga-nos quem é e
              mostramos o que se aplica a si, porquê, e até quando se pode
              candidatar.
            </p>
            <div className="lp-cta-row">
              <Link to="/register" className="lp-btn">
                Criar conta gratuita
              </Link>
              <Link to="/login" className="lp-link">
                Já tenho conta
              </Link>
            </div>
          </div>
          <MatchSlip />
        </section>

        <section className="lp-section" aria-labelledby="lp-how">
          <h2 id="lp-how">Como funciona</h2>
          <ol className="lp-steps">
            {STEPS.map((s) => (
              <li key={s.title}>
                <h3>{s.title}</h3>
                <p>{s.text}</p>
              </li>
            ))}
          </ol>
        </section>

        <section className="lp-section lp-split" aria-labelledby="lp-who">
          <div>
            <h2 id="lp-who">Para quem é</h2>
            <p className="lp-muted">
              Para qualquer organização que procura financiamento para o seu
              trabalho, do primeiro projecto à décima candidatura.
            </p>
          </div>
          <ul className="lp-audience">
            {AUDIENCE.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ul>
        </section>

        <section className="lp-section" aria-labelledby="lp-what">
          <h2 id="lp-what">O que encontra</h2>
          <dl className="lp-features">
            {FEATURES.map((f) => (
              <div key={f.title}>
                <dt>{f.title}</dt>
                <dd>{f.text}</dd>
              </div>
            ))}
          </dl>
        </section>

        <section className="lp-band">
          <h2>Comece pelo perfil da sua organização.</h2>
          <p>
            Em dois minutos fica a saber que oportunidades abertas se aplicam a
            si.
          </p>
          <Link to="/register" className="lp-btn lp-btn-light">
            Criar conta gratuita
          </Link>
        </section>
      </main>

      <footer className="lp-foot">
        <span className="brand">
          Funding<span>Intelligence</span>
        </span>
        <span>Feito para organizações de língua portuguesa.</span>
        <Link to="/login" className="lp-link">
          Entrar
        </Link>
      </footer>
    </div>
  )
}

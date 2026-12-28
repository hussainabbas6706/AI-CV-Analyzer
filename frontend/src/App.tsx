const services = ["FastAPI", "PostgreSQL", "RabbitMQ", "Redis"];

export default function App() {
  return (
    <main className="min-h-screen bg-slate-950 px-6 py-16 text-slate-100">
      <section className="mx-auto max-w-3xl">
        <p className="mb-3 text-sm font-semibold uppercase tracking-[0.2em] text-cyan-300">
          AI-assisted recruitment
        </p>
        <h1 className="text-4xl font-bold tracking-tight sm:text-6xl">
          AI CV Analyzer
        </h1>
        <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-300">
          Infrastructure is online. Candidate rankings will always be transparent
          suggestions for recruiters—not automatic rejection decisions.
        </p>
        <div className="mt-10 grid gap-4 sm:grid-cols-2">
          {services.map((service) => (
            <div
              className="rounded-xl border border-emerald-400/30 bg-slate-900 p-5"
              key={service}
            >
              <span className="inline-flex items-center gap-2 text-sm font-medium text-emerald-300">
                <span className="h-2 w-2 rounded-full bg-emerald-400" />
                {service}
              </span>
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-black text-white overflow-hidden">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top,rgba(120,119,198,0.18),transparent_40%)]" />
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_bottom_right,rgba(59,130,246,0.15),transparent_35%)]" />

      <header className="relative z-20 border-b border-white/10 backdrop-blur-xl bg-black/40">
        <div className="max-w-7xl mx-auto px-6 lg:px-8 h-20 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-2xl bg-gradient-to-br from-blue-500 to-violet-600 shadow-2xl shadow-blue-500/30" />
            <div>
              <div className="text-xl font-semibold tracking-tight">CortexTrace</div>
              <div className="text-xs text-white/50">AI Runtime Debugger</div>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <button className="px-5 py-2 rounded-xl border border-white/10 bg-white/5 hover:bg-white/10 transition text-sm">
              GitHub
            </button>

            <button className="px-5 py-2 rounded-xl bg-white text-black font-medium hover:opacity-90 transition text-sm shadow-2xl">
              Get Started
            </button>
          </div>
        </div>
      </header>

      <section className="relative z-10 pt-28 pb-24 px-6 lg:px-8">
        <div className="max-w-7xl mx-auto grid lg:grid-cols-2 gap-16 items-center">
          <div>
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full border border-white/10 bg-white/5 text-sm text-white/70 mb-8 backdrop-blur-xl">
              <div className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
              Open-source AI runtime debugger
            </div>

            <h1 className="text-5xl md:text-7xl font-semibold tracking-tight leading-[1.05] max-w-3xl">
              Debug AI workflows
              <span className="block text-white/45">with replay.</span>
            </h1>

            <p className="mt-8 text-xl text-white/60 leading-relaxed max-w-2xl">
              Trace execution, replay workflows, inspect failures, compare outputs,
              and fix AI systems faster.
            </p>

            <div className="mt-10 flex flex-wrap gap-4">
              <button className="px-7 py-4 rounded-2xl bg-white text-black font-medium text-base shadow-2xl hover:scale-[1.02] transition-transform">
                View Demo
              </button>

              <button className="px-7 py-4 rounded-2xl border border-white/10 bg-white/5 text-white hover:bg-white/10 transition text-base backdrop-blur-xl">
                Explore GitHub
              </button>
            </div>
          </div>

          <div className="relative">
            <div className="absolute inset-0 bg-gradient-to-r from-blue-500/20 to-violet-500/20 blur-3xl" />

            <div className="relative rounded-3xl border border-white/10 bg-white/[0.04] backdrop-blur-2xl shadow-[0_0_80px_rgba(59,130,246,0.15)] overflow-hidden">
              <div className="border-b border-white/10 px-6 py-4 flex items-center gap-3">
                <div className="flex gap-2">
                  <div className="h-3 w-3 rounded-full bg-red-400" />
                  <div className="h-3 w-3 rounded-full bg-yellow-400" />
                  <div className="h-3 w-3 rounded-full bg-green-400" />
                </div>

                <div className="text-sm text-white/50 ml-4">
                  CortexTrace Runtime Debugger
                </div>
              </div>

              <div className="p-6 space-y-5">
                <div className="rounded-2xl border border-white/10 bg-black/40 p-5">
                  <div className="flex items-center justify-between mb-4">
                    <div>
                      <div className="text-sm text-white/50">Workflow</div>
                      <div className="text-lg font-medium mt-1">
                        Marketing Outreach Pipeline
                      </div>
                    </div>

                    <div className="px-3 py-1 rounded-full bg-red-500/10 border border-red-500/20 text-red-300 text-xs">
                      Failed
                    </div>
                  </div>

                  <div className="space-y-4">
                    <div className="rounded-xl border border-white/10 bg-black/30 p-4 text-sm font-mono text-white/70 overflow-hidden">
                      <div className="text-red-300 mb-2">Original Output</div>
                      <div>"Hi, we offer services."</div>
                    </div>
                  </div>
                </div>

                <div className="rounded-2xl border border-blue-500/20 bg-blue-500/10 p-5">
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="text-sm text-blue-200/70">Replay Ready</div>
                      <div className="text-lg font-medium mt-1">
                        Edit prompt and replay instantly
                      </div>
                    </div>

                    <button className="px-5 py-2 rounded-xl bg-white text-black font-medium hover:opacity-90 transition">
                      Replay
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}

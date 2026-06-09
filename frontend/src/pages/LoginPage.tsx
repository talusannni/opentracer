export default function LoginPage() {
  return (
    <div className="min-h-screen bg-black text-white flex items-center justify-center">
      <div className="border border-white/10 rounded-3xl p-10 bg-white/[0.03] backdrop-blur-xl w-full max-w-md">
        <h1 className="text-3xl font-semibold mb-8">
          Login
        </h1>

        <div className="space-y-5">
          <input
            type="email"
            placeholder="Email"
            className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 outline-none"
          />

          <input
            type="password"
            placeholder="Password"
            className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 outline-none"
          />

          <button className="w-full bg-white text-black rounded-xl py-3 font-medium">
            Sign In
          </button>
        </div>
      </div>
    </div>
  )
}
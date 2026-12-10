import Link from 'next/link';
import { DollarSign, Users, TrendingUp, Brain, Layers, Activity } from 'lucide-react';

export default function Dashboard() {
  return (
    <div className="container">
      {/* Header */}
      <header className="flex items-center justify-between p-6">
        <div>
          <h1 className="text-3xl font-bold text-primary">APOS</h1>
          <p className="text-muted">Autonomous Persona Operating System</p>
        </div>
        <div className="flex items-center gap-4">
          <span className="flex items-center gap-2 text-sm">
            <span className="animate-pulse h-2 w-2 rounded-full bg-green-500"></span>
            System Online
          </span>
          <div className="flex items-center gap-2">
            <Link className="text-sm text-primary hover:underline" href="/login">
              Login
            </Link>
            <Link className="text-sm text-primary hover:underline" href="/register">
              Register
            </Link>
          </div>
        </div>
      </header>

      {/* Revenue Overview */}
      <section className="grid" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '1rem' }}>
        <div className="bg-card p-6 rounded-xl">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-muted text-sm">Total Revenue</p>
              <p className="text-2xl font-bold">$15,420.50</p>
            </div>
            <DollarSign className="h-8 w-8 text-primary" />
          </div>
          <p className="text-sm text-green-500 mt-2">+12.5% from last month</p>
        </div>

        <div className="bg-card p-6 rounded-xl">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-muted text-sm">Active Subscribers</p>
              <p className="text-2xl font-bold">2,500</p>
            </div>
            <Users className="h-8 w-8 text-primary" />
          </div>
          <p className="text-sm text-green-500 mt-2">+150 this week</p>
        </div>

        <div className="bg-card p-6 rounded-xl">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-muted text-sm">Total Followers</p>
              <p className="text-2xl font-bold">235K</p>
            </div>
            <TrendingUp className="h-8 w-8 text-primary" />
          </div>
          <p className="text-sm text-green-500 mt-2">+8.2% growth</p>
        </div>

        <div className="bg-card p-6 rounded-xl">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-muted text-sm">Swarm Decisions</p>
              <p className="text-2xl font-bold">42</p>
            </div>
            <Brain className="h-8 w-8 text-primary" />
          </div>
          <p className="text-sm text-muted mt-2">This month</p>
        </div>
      </section>

      {/* Main Content Grid */}
      <section className="grid mt-6" style={{ gridTemplateColumns: '2fr 1fr', gap: '1rem' }}>
        {/* Platform Status */}
        <div className="bg-card p-6 rounded-xl">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-semibold">Platform Status</h2>
            <Layers className="h-5 w-5 text-muted" />
          </div>
          <div className="space-y-4">
            {[
              { name: 'TikTok', status: 'connected', followers: '150K', growth: '+12%' },
              { name: 'Instagram', status: 'connected', followers: '85K', growth: '+8%' },
              { name: 'OnlyFans', status: 'connected', followers: '2.5K', revenue: '$12.5K' },
              { name: 'X (Twitter)', status: 'disconnected', followers: '0', growth: '-' },
            ].map((platform) => (
              <div key={platform.name} className="flex items-center justify-between p-3 rounded-lg bg-secondary">
                <div className="flex items-center gap-3">
                  <span className={`h-2 w-2 rounded-full ${platform.status === 'connected' ? 'bg-green-500' : 'bg-red-500'}`}></span>
                  <span className="font-medium">{platform.name}</span>
                </div>
                <div className="text-right">
                  <p className="text-sm">{platform.followers}</p>
                  <p className="text-xs text-muted">{platform.growth || platform.revenue}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Quick Actions */}
        <div className="bg-card p-6 rounded-xl">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-semibold">Quick Actions</h2>
            <Activity className="h-5 w-5 text-muted" />
          </div>
          <div className="space-y-3">
            <button className="w-full p-3 rounded-lg bg-primary text-primary-foreground font-medium">
              Generate Content
            </button>
            <button className="w-full p-3 rounded-lg bg-secondary font-medium">
              Start Swarm Debate
            </button>
            <button className="w-full p-3 rounded-lg bg-secondary font-medium">
              Hire Agent
            </button>
            <button className="w-full p-3 rounded-lg bg-secondary font-medium">
              View Analytics
            </button>
          </div>
        </div>
      </section>

      {/* Active Persona */}
      <section className="bg-card p-6 rounded-xl mt-6">
        <h2 className="text-xl font-semibold mb-4">Active Persona</h2>
        <div className="flex items-center gap-4">
          <div className="h-16 w-16 rounded-full bg-primary flex items-center justify-center">
            <span className="text-2xl font-bold">L</span>
          </div>
          <div>
            <h3 className="text-lg font-medium">Luna</h3>
            <p className="text-muted text-sm">AI Lifestyle Influencer</p>
            <div className="flex gap-2 mt-2">
              <span className="px-2 py-1 rounded-full bg-secondary text-xs">Confident</span>
              <span className="px-2 py-1 rounded-full bg-secondary text-xs">Playful</span>
              <span className="px-2 py-1 rounded-full bg-secondary text-xs">Authentic</span>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}

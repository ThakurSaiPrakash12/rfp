import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, Filter, FileText, CheckCircle, Clock, AlertCircle, ArrowRight, Calendar } from 'lucide-react';

const History = () => {
    const navigate = useNavigate();
    const [searchTerm, setSearchTerm] = useState('');
    const [filter, setFilter] = useState('All');

    // TODO: Fetch history data from backend API
    const historyData = [];

    const filteredData = historyData.filter(item => {
        const matchesSearch = item.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
            item.client.toLowerCase().includes(searchTerm.toLowerCase());
        const matchesFilter = filter === 'All' || item.status === filter;
        return matchesSearch && matchesFilter;
    });

    const getStatusIcon = (status) => {
        switch (status) {
            case 'Completed': return <CheckCircle size={16} strokeWidth={2} />;
            case 'Processing': return <Clock size={16} strokeWidth={2} />;
            case 'Failed': return <AlertCircle size={16} strokeWidth={2} />;
            default: return <FileText size={16} strokeWidth={2} />;
        }
    };

    return (
        <div className="min-h-screen px-6 py-12">
            <div className="mx-auto max-w-7xl">
                <header className="mb-8 flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                        <h1 className="text-3xl font-bold tracking-tight text-foreground">RFP History</h1>
                        <p className="mt-2 text-sm text-muted-foreground">Archive of all analyzed and processed requests.</p>
                    </div>
                    <div className="flex flex-col gap-3 sm:flex-row">
                        <div className="relative">
                            <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" size={18} strokeWidth={2} />
                            <input
                                type="text"
                                placeholder="Search history..."
                                className="h-10 w-full rounded-lg border border-white/10 bg-white/[0.02] pl-10 pr-4 text-sm text-foreground placeholder:text-muted-foreground focus:border-primary/50 focus:outline-none focus:ring-2 focus:ring-primary/20 sm:w-64"
                                value={searchTerm}
                                onChange={(e) => setSearchTerm(e.target.value)}
                            />
                        </div>
                        <div className="relative">
                            <Filter size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" strokeWidth={2} />
                        <select
                            className="h-10 appearance-none rounded-lg border border-white/10 bg-white/[0.02] pl-10 pr-10 text-sm text-foreground focus:border-primary/50 focus:outline-none focus:ring-2 focus:ring-primary/20"
                            value={filter}
                            onChange={(e) => setFilter(e.target.value)}
                        >
                            <option value="All">All Status</option>
                            <option value="Completed">Completed</option>
                            <option value="Processing">Processing</option>
                            <option value="Failed">Failed</option>
                        </select>
                    </div>
                </div>
            </header>

            <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                {filteredData.length > 0 ? (
                    filteredData.map((item) => (
                        <div key={item.id} className="glass-panel group rounded-xl p-6 transition-all hover:-translate-y-1 hover:border-white/20">
                            <div className="mb-4 flex items-center justify-between">
                                <span className="rounded-md bg-white/5 px-2 py-1 text-xs font-mono font-medium text-muted-foreground">
                                    {item.id.toUpperCase()}
                                </span>
                                <span className={`flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${
                                    item.status === 'Completed' ? 'bg-green-500/10 text-green-400' :
                                    item.status === 'Processing' ? 'bg-blue-500/10 text-blue-400' :
                                    'bg-red-500/10 text-red-400'
                                }`}>
                                    {getStatusIcon(item.status)}
                                    {item.status}
                                </span>
                            </div>

                            <h3 className="mb-2 text-lg font-semibold text-foreground">{item.title}</h3>
                            <p className="mb-4 text-sm text-primary">{item.client}</p>

                            <div className="mb-4 space-y-2 border-t border-white/5 pt-4">
                                <div className="flex items-center gap-2 text-xs text-muted-foreground">
                                    <Calendar size={14} strokeWidth={2} />
                                    <span>{item.date}</span>
                                </div>
                                <div className="flex items-center justify-between text-xs">
                                    <span className="text-muted-foreground">Value:</span>
                                    <span className="font-semibold text-foreground">{item.value}</span>
                                </div>
                            </div>

                            <div>
                                {item.status === 'Completed' ? (
                                    <button
                                        className="flex w-full items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white transition-all hover:bg-primary/90"
                                        onClick={() => navigate(`/report?rfp=${item.id}`)}
                                    >
                                        View Report 
                                        <ArrowRight size={16} strokeWidth={2} />
                                    </button>
                                ) : (
                                    <button className="w-full rounded-lg bg-white/5 px-4 py-2.5 text-sm font-medium text-muted-foreground" disabled>
                                        {item.status === 'Processing' ? 'Analysis in Progress' : 'View Error Log'}
                                    </button>
                                )}
                            </div>
                        </div>
                    ))
                ) : (
                    <div className="col-span-full flex flex-col items-center justify-center rounded-xl border border-dashed border-white/10 bg-white/[0.01] py-16 text-center">
                        <FileText size={48} className="mb-4 text-muted-foreground opacity-50" strokeWidth={1.5} />
                        <h3 className="mb-2 text-xl font-semibold text-foreground">No History Found</h3>
                        <p className="max-w-md text-sm text-muted-foreground">Your RFP analysis history will appear here once you process proposals.</p>
                    </div>
                )}
            </div>
            </div>
        </div>
    );
};

export default History;

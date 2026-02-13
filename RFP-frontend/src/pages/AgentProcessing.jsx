import React, { useState, useEffect, useRef } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { FileSearch, Microscope, Calculator, CheckCircle, Loader, Terminal, Activity, Database, TrendingUp, Clock, FileCheck, AlertCircle, Server, XCircle, Search, Filter, Download, RefreshCw, Copy, Check } from 'lucide-react';
import styles from './AgentProcessing.module.css';
import { getRFPStatus, getAllRFPs, getProcessingLogs } from '../services/api';

const AgentProcessing = () => {
    const navigate = useNavigate();
    const location = useLocation();
    const { jobId, source } = location.state || {};
    const wsRef = useRef(null);
    const pollIntervalRef = useRef(null);
    const hasCompletedRef = useRef(false);
    const seenLogsRef = useRef(new Set());
    const logCounterRef = useRef(0);
    const [activeStage, setActiveStage] = useState(0);
    const [logs, setLogs] = useState([]);
    const [logFilter, setLogFilter] = useState('all');
    const [searchTerm, setSearchTerm] = useState('');
    const [processingError, setProcessingError] = useState(null);
    const [actualRfpId, setActualRfpId] = useState(null);
    const [metrics, setMetrics] = useState({
        totalRequests: 0,
        matchedProducts: 0,
        processingSpeed: 0,
        accuracy: 0
    });
    const [agentStats, setAgentStats] = useState([
        { name: 'Sales Agent', status: 'queued', progress: 0, tasksCompleted: 0, duration: 0, phase: 'Pending' },
        { name: 'Technical Agent', status: 'queued', progress: 0, tasksCompleted: 0, duration: 0, phase: 'Pending' },
        { name: 'Price Agent', status: 'queued', progress: 0, tasksCompleted: 0, duration: 0, phase: 'Pending' }
    ]);
    const [systemMetrics, setSystemMetrics] = useState({
        cpuUsage: 0,
        memoryUsage: 0,
        networkLatency: 0,
        throughput: 0
    });
    const [copySuccess, setCopySuccess] = useState(false);

    const stages = [
        { id: 0, name: 'Sales Agent', icon: FileSearch, label: 'RFP Document Processing', color: '#0EA5E9', description: 'Extracting requirements and metadata' },
        { id: 1, name: 'Technical Agent', icon: Microscope, label: 'Specification Matching', color: '#8B5CF6', description: 'Matching requirements to product catalog' },
        { id: 2, name: 'Price Agent', icon: Calculator, label: 'Commercial Analysis', color: '#10B981', description: 'Cost calculation and proposal generation' },
    ];

    const addLog = (message, type = 'info', severity = 'INFO') => {
        // Create a unique hash for this log
        const logHash = `${message}-${severity}`;
        
        // Skip if we've already added this exact log
        if (seenLogsRef.current.has(logHash)) {
            return;
        }
        
        seenLogsRef.current.add(logHash);
        logCounterRef.current += 1;
        
        const timestamp = new Date().toISOString();
        setLogs(prev => [...prev, { 
            timestamp, 
            message, 
            type,
            severity,
            id: `log-${Date.now()}-${logCounterRef.current}`
        }]);
    };

    const updateAgentStats = (agentIndex, updates) => {
        setAgentStats(prev => {
            const newStats = [...prev];
            newStats[agentIndex] = { ...newStats[agentIndex], ...updates };
            return newStats;
        });
    };

    const updateMetrics = (updates) => {
        setMetrics(prev => ({ ...prev, ...updates }));
    };

    const updateSystemMetrics = () => {
        setSystemMetrics({
            cpuUsage: Math.min(95, 45 + Math.random() * 20),
            memoryUsage: Math.min(90, 60 + Math.random() * 15),
            networkLatency: 15 + Math.random() * 10,
            throughput: 150 + Math.random() * 50
        });
    };

    const handleCopyLogs = async () => {
        try {
            // Format logs as text
            const logsText = filteredLogs.map(log => {
                const timestamp = new Date(log.timestamp).toLocaleTimeString();
                return `[${timestamp}] ${log.severity}: ${log.message}`;
            }).join('\n');

            // Copy to clipboard
            await navigator.clipboard.writeText(logsText);
            
            // Show success feedback
            setCopySuccess(true);
            setTimeout(() => setCopySuccess(false), 2000);
        } catch (err) {
            console.error('Failed to copy logs:', err);
            alert('Failed to copy logs to clipboard');
        }
    };

    const filteredLogs = logs.filter(log => {
        const matchesFilter = logFilter === 'all' || log.severity.toLowerCase() === logFilter.toLowerCase();
        const matchesSearch = searchTerm === '' || log.message.toLowerCase().includes(searchTerm.toLowerCase());
        return matchesFilter && matchesSearch;
    });

    const getStageIndex = (stageName) => {
        const stageMap = {
            'sales_agent': 0,
            'technical_agent': 1,
            'tech_agent': 1,
            'pricing_agent': 2,
            'price_agent': 2
        };
        return stageMap[stageName?.toLowerCase()] ?? 0;
    };

    useEffect(() => {
        // Check if we have a job ID
        if (!jobId) {
            addLog('No job ID provided, cannot connect to backend', 'error', 'ERROR');
            setProcessingError('No job ID provided');
            return;
        }

        addLog(`Connecting to RFP processing job: ${jobId}`, 'info', 'INFO');
        addLog(`Source: ${source || 'Unknown'}`, 'info', 'INFO');

        const systemInterval = setInterval(updateSystemMetrics, 2000);
        const startTime = Date.now();

        // Poll status and logs from the backend
        pollIntervalRef.current = setInterval(async () => {
            // Don't poll if already completed
            if (hasCompletedRef.current) {
                return;
            }

            try {
                // Get runner status - check for completion first
                const status = await getRFPStatus(jobId);
                console.log('[AgentProcessing] Runner status:', status);
                
                // Check if completed (stop polling)
                if (status.state === 'completed' || status.status === 'completed') {
                    console.log('[AgentProcessing] Completion detected! Stopping polling...');
                    hasCompletedRef.current = true;
                    clearInterval(pollIntervalRef.current);
                    clearInterval(systemInterval);
                    
                    // Mark all agents as completed
                    setActiveStage(2);
                    updateAgentStats(0, { status: 'completed', progress: 100 });
                    updateAgentStats(1, { status: 'completed', progress: 100 });
                    updateAgentStats(2, { status: 'completed', progress: 100, phase: 'Complete' });
                    
                    const totalTime = ((Date.now() - startTime) / 1000).toFixed(1);
                    addLog(`Processing completed in ${totalTime}s`, 'success', 'SUCCESS');
                    addLog('Final proposal generated', 'success', 'SUCCESS');
                    updateMetrics({ processingSpeed: parseFloat(totalTime) });
                    
                    // Get the actual RFP ID for navigation
                    const rfpsData = await getAllRFPs();
                    const latestRfp = rfpsData.rfps && rfpsData.rfps.length > 0 ? rfpsData.rfps[0] : null;
                    const navRfpId = latestRfp?.rfp_id || actualRfpId || jobId;
                    console.log('[AgentProcessing] Navigating to report with ID:', navRfpId);
                    
                    // Navigate to results page
                    setTimeout(() => {
                        navigate(`/report?rfpId=${navRfpId}`);
                    }, 1500);
                    
                    return;
                }
                
                // Get all RFPs to find the latest one
                const rfpsData = await getAllRFPs();
                const latestRfp = rfpsData.rfps && rfpsData.rfps.length > 0 ? rfpsData.rfps[0] : null;
                
                if (latestRfp) {
                    // Store actual rfp_id for navigation
                    if (latestRfp.rfp_id && !actualRfpId) {
                        setActualRfpId(latestRfp.rfp_id);
                    }
                    
                    // Update based on current stage - SEQUENTIAL ONLY
                    const stage = latestRfp.current_stage || 'discovery';
                    
                    // SALES AGENT (Stage 0)
                    if (stage.includes('sales') || stage === 'discovery') {
                        if (activeStage === 0) {
                            // Only update if we're already at sales stage
                            updateAgentStats(0, {
                                status: stage === 'sales_complete' ? 'completed' : 'active',
                                progress: stage === 'sales_complete' ? 100 : 50,
                                phase: latestRfp.sales_agent?.status || 'Processing'
                            });
                        } else {
                            // Start sales agent
                            setActiveStage(0);
                            updateAgentStats(0, {
                                status: 'active',
                                progress: 50,
                                phase: 'Processing'
                            });
                        }
                        
                        if (latestRfp.sales_agent?.rfp_title) {
                            addLog(`RFP Found: ${latestRfp.sales_agent.rfp_title}`, 'success', 'SUCCESS');
                        }
                    }
                    
                    // TECHNICAL AGENT (Stage 1) - Only start after sales completes
                    if (stage === 'sales_complete' || stage.includes('technical')) {
                        // Mark sales as complete first
                        updateAgentStats(0, { status: 'completed', progress: 100 });
                        
                        if (stage.includes('technical')) {
                            setActiveStage(1);
                            updateAgentStats(1, {
                                status: stage === 'technical_complete' ? 'completed' : 'active',
                                progress: stage === 'technical_complete' ? 100 : 50,
                                phase: 'Matching products'
                            });
                            
                            if (latestRfp.technical_agent?.matched_skus) {
                                const skuCount = latestRfp.technical_agent.matched_skus.length;
                                addLog(`Matched ${skuCount} products`, 'success', 'SUCCESS');
                                updateMetrics({ matchedProducts: skuCount });
                            }
                        }
                    }
                    
                    // PRICING AGENT (Stage 2) - Only start after technical completes
                    if (stage === 'technical_complete' || stage.includes('pricing')) {
                        // Mark technical as complete first
                        updateAgentStats(0, { status: 'completed', progress: 100 });
                        updateAgentStats(1, { status: 'completed', progress: 100 });
                        
                        setActiveStage(2);
                        updateAgentStats(2, {
                            status: 'active',
                            progress: 50,
                            phase: 'Calculating pricing'
                        });
                        
                        if (latestRfp.pricing_agent?.total_estimated_quote) {
                            addLog(`Total Quote: $${latestRfp.pricing_agent.total_estimated_quote}`, 'success', 'SUCCESS');
                        }
                    }
                    
                    if (stage.includes('failed')) {
                        setProcessingError('Processing failed');
                        addLog('Error during processing', 'error', 'ERROR');
                        hasCompletedRef.current = true;
                        clearInterval(pollIntervalRef.current);
                        clearInterval(systemInterval);
                    }
                }
                
                // Get logs (only recent ones to avoid duplicates)
                const logsData = await getProcessingLogs(50);
                if (logsData.lines && logsData.lines.length > 0) {
                    // Only add the last 10 logs to avoid overwhelming the UI
                    logsData.lines.slice(-10).forEach(line => {
                        if (line && line.trim()) {
                            const logType = line.includes('ERROR') || line.includes('❌') ? 'error' : 
                                          line.includes('SUCCESS') || line.includes('✓') || line.includes('Complete') ? 'success' : 'info';
                            // addLog will handle duplicate checking via seenLogsRef
                            addLog(line.trim(), logType, logType.toUpperCase());
                        }
                    });
                }
                
            } catch (error) {
                console.error('Polling error:', error);
            }
        }, 2000);

        // Legacy WebSocket code replaced with polling
        /*wsRef.current = connectWebSocket(jobId, {
            onOpen: () => {
                addLog('Connected to processing server', 'success', 'SUCCESS');
            },
            onMessage: (data) => {
                console.log('WebSocket message:', data);
                
                // Handle different message types
                switch (data.type) {
                    case 'connected':
                        addLog(data.message || 'WebSocket connected', 'success', 'SUCCESS');
                        break;
                        
                    case 'status_update':
                        const stageIdx = getStageIndex(data.stage);
                        setActiveStage(stageIdx);
                        updateAgentStats(stageIdx, { 
                            status: data.status,
                            progress: data.progress || 0,
                            phase: data.message || 'Processing'
                        });
                        break;
                        
                    case 'log':
                        addLog(data.message, data.log_type || 'info', data.log_type?.toUpperCase() || 'INFO');
                        break;
                        
                    case 'progress_update':
                        const progressStageIdx = getStageIndex(data.stage);
                        updateAgentStats(progressStageIdx, { 
                            progress: data.progress || 0
                        });
                        break;
                        
                    case 'completed':
                        const totalTime = ((Date.now() - startTime) / 1000).toFixed(1);
                        addLog(`Processing completed in ${totalTime}s`, 'success', 'SUCCESS');
                        updateMetrics({ processingSpeed: parseFloat(totalTime) });
                        
                        // Mark all agents as completed
                        setAgentStats(prev => prev.map(agent => ({
                            ...agent,
                            status: 'completed',
                            progress: 100
                        })));
                        
                        // Navigate to results page after a short delay
                        setTimeout(() => {
                            navigate(`/report?jobId=${jobId}`);
                        }, 1500);
                        break;
                        
                    case 'error':
                        addLog(`Error: ${data.message}`, 'error', 'ERROR');
                        setProcessingError(data.message);
                        
                        // Mark current stage as failed
                        setAgentStats(prev => {
                            const newStats = [...prev];
                            newStats[activeStage] = { 
                                ...newStats[activeStage], 
                                status: 'failed' 
                            };
                            return newStats;
                        });
                        break;
                }
            }
        });*/
        
        // Cleanup
        return () => {
            hasCompletedRef.current = true;
            clearInterval(systemInterval);
            if (pollIntervalRef.current) {
                clearInterval(pollIntervalRef.current);
            }
        };
    }, [navigate, jobId, source]);

    return (
        <div className={styles.container}>
            {/* Header Section */}
            <div className={styles.header}>
                <div className={styles.headerContent}>
                    <h1 className={styles.title}>
                        RFP Processing Workflow
                    </h1>
                    <p className={styles.subtitle}>High-Speed Fiber Optic Network Expansion • MetroCity Telecom</p>
                </div>
                <div className={styles.headerStats}>
                    <div className={styles.headerStat}>
                        <Clock size={18} />
                        <div>
                            <span className={styles.statValue}>{metrics.processingSpeed || '--'}s</span>
                            <span className={styles.statLabel}>Elapsed Time</span>
                        </div>
                    </div>
                    <div className={styles.headerStat}>
                        <Database size={18} />
                        <div>
                            <span className={styles.statValue}>{metrics.matchedProducts}/3</span>
                            <span className={styles.statLabel}>Items Matched</span>
                        </div>
                    </div>
                    <div className={styles.headerStat}>
                        <TrendingUp size={18} />
                        <div>
                            <span className={styles.statValue}>{metrics.accuracy || '--'}%</span>
                            <span className={styles.statLabel}>Confidence</span>
                        </div>
                    </div>
                </div>
            </div>

            {/* Main Grid Layout */}
            <div className={styles.mainGrid}>
                {/* Left Column - Agent Cards */}
                <div className={styles.leftColumn}>
                    {/* Architectural Flow Diagram */}
                    <div className={styles.architecturalFlow}>
                        <div className={styles.flowTitle}>Processing Pipeline</div>
                        {stages.map((stage, index) => {
                            const isActive = index === activeStage;
                            const isCompleted = index < activeStage;
                            const stats = agentStats[index];
                            return (
                                <React.Fragment key={`flow-${stage.id}`}>
                                    <div className={`${styles.flowNode} ${isActive ? styles.flowActive : ''} ${isCompleted ? styles.flowCompleted : ''}`}>
                                        <div className={styles.flowIcon}>
                                            <stage.icon size={16} />
                                        </div>
                                        <span>{stage.name}</span>
                                        {isActive && (
                                            <div className={styles.flowPulse}></div>
                                        )}
                                    </div>
                                    {index < stages.length - 1 && (
                                        <div className={styles.flowConnector}>
                                            <div className={`${styles.flowLine} ${(isActive || isCompleted) ? styles.flowLineActive : ''}`}>
                                                {isActive && (
                                                    <>
                                                        <div className={styles.flowParticle} style={{ animationDelay: '0s' }}></div>
                                                        <div className={styles.flowParticle} style={{ animationDelay: '0.5s' }}></div>
                                                        <div className={styles.flowParticle} style={{ animationDelay: '1s' }}></div>
                                                    </>
                                                )}
                                            </div>
                                        </div>
                                    )}
                                </React.Fragment>
                            );
                        })}
                    </div>
                    
                    <div className={styles.stageContainer}>
                        {stages.map((stage, index) => {
                            const isActive = index === activeStage;
                            const isCompleted = index < activeStage;
                            const stats = agentStats[index];

                            return (
                                <div key={stage.id} className={`${styles.stageCard} ${isActive ? styles.active : ''} ${isCompleted ? styles.completed : ''} glass-panel`}>
                                    {/* Data Flow Animation */}
                                    {isActive && (
                                        <>
                                            <div className={styles.dataFlowTop}>
                                                <div className={styles.dataStream} style={{ animationDelay: '0s' }}></div>
                                                <div className={styles.dataStream} style={{ animationDelay: '0.3s' }}></div>
                                                <div className={styles.dataStream} style={{ animationDelay: '0.6s' }}></div>
                                            </div>
                                            <div className={styles.cardGlow} style={{ '--glow-color': stage.color }}></div>
                                        </>
                                    )}
                                    <div className={styles.cardHeader}>
                                        <div className={`${styles.iconWrapper} ${isActive ? styles.iconActive : ''}`} style={{ background: `${stage.color}15`, color: stage.color, border: `2px solid ${stage.color}30` }}>
                                            {isCompleted ? <CheckCircle size={22} /> : <stage.icon size={22} />}
                                            {isActive && <div className={styles.iconRipple} style={{ borderColor: stage.color }}></div>}
                                        </div>
                                        <div className={styles.stageInfo}>
                                            <h3>{stage.name}</h3>
                                            <p>{stage.description}</p>
                                        </div>
                                        <div className={styles.statusBadge} data-status={stats.status}>
                                            {stats.status === 'active' && <Loader className={styles.spinner} size={12} />}
                                            {stats.status === 'completed' && <CheckCircle size={12} />}
                                            {stats.status === 'queued' && <Clock size={12} />}
                                            {stats.status === 'failed' && <XCircle size={12} />}
                                            <span>{stats.status.charAt(0).toUpperCase() + stats.status.slice(1)}</span>
                                        </div>
                                    </div>
                                    
                                    {/* Progress Bar */}
                                    {stats.status !== 'queued' && (
                                        <div className={styles.progressContainer}>
                                            <div className={styles.progressLabel}>
                                                <span className={styles.progressPhase}>{stats.phase}</span>
                                                <span className={styles.progressPercent}>{stats.progress}%</span>
                                            </div>
                                            <div className={styles.progressBar}>
                                                <div 
                                                    className={styles.progressFill} 
                                                    style={{ width: `${stats.progress}%`, background: stage.color }}
                                                ></div>
                                            </div>
                                        </div>
                                    )}

                                    {/* Agent Metrics */}
                                    <div className={styles.agentMetrics}>
                                        <div className={styles.metricItem}>
                                            <FileCheck size={14} />
                                            <span>{stats.tasksCompleted} tasks completed</span>
                                        </div>
                                        <div className={styles.metricItem}>
                                            <Clock size={14} />
                                            <span>{stats.duration > 0 ? `${stats.duration}s` : '--'}</span>
                                        </div>
                                    </div>
                                    
                                    {isActive && (
                                        <div className={styles.activeIndicator} style={{ borderLeft: `3px solid ${stage.color}` }}></div>
                                    )}
                                </div>
                            );
                        })}
                    </div>

                    {/* System Health Monitor */}
                    <div className={`${styles.systemHealth} glass-panel`}>
                        <div className={styles.sectionHeader}>
                            <Server size={18} />
                            <h3>System Resources</h3>
                        </div>
                        <div className={styles.resourceMetrics}>
                            <div className={styles.resourceItem}>
                                <div className={styles.resourceLabel}>
                                    <span>CPU Usage</span>
                                    <span className={styles.resourceValue}>{systemMetrics.cpuUsage.toFixed(1)}%</span>
                                </div>
                                <div className={styles.resourceBar}>
                                    <div 
                                        className={styles.resourceFill} 
                                        style={{ width: `${systemMetrics.cpuUsage}%`, background: systemMetrics.cpuUsage > 80 ? '#EF4444' : '#06B6D4' }}
                                    ></div>
                                </div>
                            </div>
                            <div className={styles.resourceItem}>
                                <div className={styles.resourceLabel}>
                                    <span>Memory</span>
                                    <span className={styles.resourceValue}>{systemMetrics.memoryUsage.toFixed(1)}%</span>
                                </div>
                                <div className={styles.resourceBar}>
                                    <div 
                                        className={styles.resourceFill} 
                                        style={{ width: `${systemMetrics.memoryUsage}%`, background: '#8B5CF6' }}
                                    ></div>
                                </div>
                            </div>
                            <div className={styles.resourceItem}>
                                <div className={styles.resourceLabel}>
                                    <span>Network Latency</span>
                                    <span className={styles.resourceValue}>{systemMetrics.networkLatency.toFixed(0)}ms</span>
                                </div>
                                <div className={styles.resourceBar}>
                                    <div 
                                        className={styles.resourceFill} 
                                        style={{ width: `${(systemMetrics.networkLatency / 50) * 100}%`, background: '#10B981' }}
                                    ></div>
                                </div>
                            </div>
                            <div className={styles.resourceItem}>
                                <div className={styles.resourceLabel}>
                                    <span>Throughput</span>
                                    <span className={styles.resourceValue}>{systemMetrics.throughput.toFixed(0)} req/s</span>
                                </div>
                                <div className={styles.resourceBar}>
                                    <div 
                                        className={styles.resourceFill} 
                                        style={{ width: `${(systemMetrics.throughput / 250) * 100}%`, background: '#F59E0B' }}
                                    ></div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Right Column - Processing Logs */}
                <div className={styles.rightColumn}>
                    <div className={`${styles.terminal} glass-panel`}>
                        <div className={styles.terminalHeader}>
                            <div className={styles.terminalTitle}>
                                <Terminal size={16} />
                                <span>Processing Logs</span>
                                <span className={styles.logCount}>({filteredLogs.length})</span>
                            </div>
                            <div className={styles.logControls}>
                                <div className={styles.searchBox}>
                                    <Search size={14} />
                                    <input 
                                        type="text" 
                                        placeholder="Search logs..."
                                        value={searchTerm}
                                        onChange={(e) => setSearchTerm(e.target.value)}
                                        className={styles.searchInput}
                                    />
                                </div>
                                <select 
                                    value={logFilter} 
                                    onChange={(e) => setLogFilter(e.target.value)}
                                    className={styles.filterSelect}
                                >
                                    <option value="all">All Levels</option>
                                    <option value="info">Info</option>
                                    <option value="success">Success</option>
                                    <option value="warning">Warning</option>
                                    <option value="error">Error</option>
                                </select>
                                <button 
                                    className={styles.iconButton} 
                                    title="Copy all logs" 
                                    onClick={handleCopyLogs}
                                >
                                    {copySuccess ? <Check size={14} /> : <Copy size={14} />}
                                </button>
                                <button className={styles.iconButton} title="Export logs">
                                    <Download size={14} />
                                </button>
                            </div>
                        </div>
                        <div className={styles.logContent}>
                            {filteredLogs.map((log) => (
                                <div key={log.id} className={`${styles.logLine} ${styles[log.severity.toLowerCase()]}`}>
                                    <span className={styles.timestamp}>{new Date(log.timestamp).toLocaleTimeString()}</span>
                                    <span className={styles.logSeverity} data-severity={log.severity}>{log.severity}</span>
                                    <span className={styles.message}>{log.message}</span>
                                </div>
                            ))}
                            {filteredLogs.length === 0 && (
                                <div className={styles.emptyState}>
                                    <Terminal size={32} />
                                    <p>No logs match the current filter</p>
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default AgentProcessing;

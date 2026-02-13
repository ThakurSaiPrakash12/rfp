import React, { useState, useEffect } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { FileText, Download, ArrowLeft, FileCheck, CheckCircle, Loader } from 'lucide-react';
import styles from './FinalResponse.module.css';
import { getRFPResult, getFinalProposal } from '../services/api';

const FinalResponse = () => {
    const [searchParams] = useSearchParams();
    const navigate = useNavigate();
    // Accept both rfpId and jobId for compatibility
    const rfpId = searchParams.get('rfpId') || searchParams.get('jobId');
    const [rfp, setRfp] = useState(null);
    const [proposalData, setProposalData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [activeTab, setActiveTab] = useState('executive');
    const [markdownContent, setMarkdownContent] = useState('');
    const [parsedSections, setParsedSections] = useState({});

    const tabs = [
        { id: 'executive', label: 'Executive Summary', icon: FileText },
        { id: 'technical', label: 'Technical Response', icon: FileCheck },
        { id: 'pricing', label: 'Pricing', icon: FileText },
        { id: 'full', label: 'Full Proposal', icon: FileText }
    ];

    useEffect(() => {
        const fetchProposal = async () => {
            if (!rfpId) {
                setError('No RFP ID provided');
                setLoading(false);
                return;
            }

            try {
                setLoading(true);
                
                // Fetch final_proposal.md first
                const proposalResponse = await getFinalProposal();
                
                if (proposalResponse.exists && proposalResponse.content) {
                    setMarkdownContent(proposalResponse.content);
                    
                    // Parse markdown sections by ## headings
                    const sections = {};
                    const lines = proposalResponse.content.split('\n');
                    let currentSection = '';
                    let currentContent = [];
                    
                    lines.forEach(line => {
                        if (line.startsWith('## ')) {
                            // Save previous section
                            if (currentSection) {
                                sections[currentSection] = currentContent.join('\n').trim();
                            }
                            // Start new section
                            currentSection = line.replace('## ', '').trim();
                            currentContent = [];
                        } else if (currentSection) {
                            currentContent.push(line);
                        }
                    });
                    
                    // Save last section
                    if (currentSection) {
                        sections[currentSection] = currentContent.join('\n').trim();
                    }
                    
                    setParsedSections(sections);
                }
                
                // Also fetch RFP data from database
                const rfpData = await getRFPResult(rfpId);
                
                // Extract data from the dashboard API response
                const { sales_agent, technical_agent, pricing_agent } = rfpData;
                
                // Set RFP metadata
                setRfp({
                    id: rfpId,
                    title: sales_agent?.rfp_title || 'RFP Proposal',
                    client: 'Client', // Not available in current API
                    requirements: technical_agent?.matched_skus || []
                });
                
                // Parse and set proposal data
                setProposalData({
                    summary: sales_agent?.summary || '',
                    technicalItems: (technical_agent?.matched_skus || []).map(item => ({
                        item: item.rfp_item || item.description || 'Item',
                        sku: item.recommended_sku || item.product_sku || 'N/A',
                        match: item.spec_match_percent ? `${item.spec_match_percent}%` : '90%',
                        reasoning: item.reasoning || item.match_justification || ''
                    })),
                    commercialItems: (pricing_agent?.line_items || []).map(item => ({
                        description: item.description || item.item_name || '',
                        qty: item.quantity?.toString() || '1',
                        unitPrice: item.unit_price ? `$${item.unit_price}` : '$0.00',
                        total: item.extended_price ? `$${item.extended_price}` : '$0.00'
                    })),
                    total: pricing_agent?.total_estimated_quote || '0.00',
                    rawReport: proposalResponse.content || null
                });
                
                setLoading(false);
            } catch (err) {
                console.error('Failed to load proposal:', err);
                setError(err.message || 'Failed to load proposal data');
                setLoading(false);
            }
        };

        fetchProposal();
    }, [rfpId]);

    if (loading) {
        return (
            <div className={styles.loading}>
                <Loader size={48} className="animate-spin" />
                <p>Loading Proposal...</p>
            </div>
        );
    }

    if (error) {
        return (
            <div className={styles.error}>
                <p>Error: {error}</p>
                <button onClick={() => navigate('/')}>Back to Home</button>
            </div>
        );
    }

    if (!rfp) return <div className={styles.loading}>No proposal data available</div>;

    const handleDownloadProposal = () => {
        // Create a text version of the full proposal
        let proposalContent = '';
        
        // Use markdown content if available, otherwise fallback
        if (markdownContent) {
            proposalContent = markdownContent;
        } else if (proposalData && proposalData.rawReport) {
            proposalContent = proposalData.rawReport;
        } else if (proposalData) {
            proposalContent = `
============================================================
FINAL PROPOSAL: ${rfp.title}
============================================================

Client: ${rfp.client}
RFP ID: ${rfp.id.toUpperCase()}
Date: ${new Date().toLocaleDateString()}

============================================================
EXECUTIVE SUMMARY
============================================================

${proposalData.summary || 'Comprehensive proposal for ' + rfp.title}

============================================================
TECHNICAL SOLUTION
============================================================

${proposalData.technicalItems && proposalData.technicalItems.length > 0 ? proposalData.technicalItems.map((item, i) => `
${i + 1}. ${item.item}
   Recommended SKU: ${item.sku}
   Spec Match: ${item.match}
   Reasoning: ${item.reasoning}
`).join('\n') : 'No technical items available'}

============================================================
COMMERCIAL PROPOSAL
============================================================

${proposalData.commercialItems && proposalData.commercialItems.length > 0 ? proposalData.commercialItems.map(item => `${item.description.padEnd(50)} | ${item.qty.padEnd(12)} | ${item.unitPrice.padEnd(12)} | ${item.total}`).join('\n') : 'No commercial items available'}

TOTAL PROJECT COST: $${proposalData.total}

============================================================
PAYMENT TERMS
============================================================

Net 30 days from invoice date. Standard delivery terms apply (Ex Works).

============================================================
`;
        }
        
        // Create and download the file
        const fileExtension = markdownContent ? 'md' : 'txt';
        const blob = new Blob([proposalContent], { type: markdownContent ? 'text/markdown' : 'text/plain' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `Final_Proposal_${rfp.id}_${new Date().toISOString().split('T')[0]}.${fileExtension}`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);
    };

    const renderMarkdown = (content) => {
        // Simple markdown renderer for basic formatting
        if (!content) return null;
        
        return content.split('\n').map((line, i) => {
            // Headers
            if (line.startsWith('### ')) {
                return <h3 key={i}>{line.replace('### ', '')}</h3>;
            } else if (line.startsWith('## ')) {
                return <h2 key={i}>{line.replace('## ', '')}</h2>;
            } else if (line.startsWith('# ')) {
                return <h1 key={i}>{line.replace('# ', '')}</h1>;
            }
            // Bold
            else if (line.includes('**')) {
                const parts = line.split('**');
                return (
                    <p key={i}>
                        {parts.map((part, j) => j % 2 === 1 ? <strong key={j}>{part}</strong> : part)}
                    </p>
                );
            }
            // List items
            else if (line.trim().startsWith('- ')) {
                return <li key={i}>{line.replace(/^[\s-]*/, '')}</li>;
            }
            // Separator
            else if (line.trim() === '---' || line.trim() === '===') {
                return <hr key={i} />;
            }
            // Regular paragraph
            else if (line.trim()) {
                return <p key={i}>{line}</p>;
            }
            // Empty line
            return <br key={i} />;
        });
    };

    const renderTabContent = () => {
        switch (activeTab) {
            case 'executive':
                // Try to use parsed section first, fallback to structured data
                if (parsedSections['Executive Summary']) {
                    return (
                        <div className={styles.tabContent}>
                            {renderMarkdown(parsedSections['Executive Summary'])}
                        </div>
                    );
                }
                return (
                    <div className={styles.tabContent}>
                        <h2>Executive Summary</h2>
                        {proposalData && proposalData.summary ? (
                            <p className={styles.leadParagraph}>
                                {proposalData.summary}
                            </p>
                        ) : (
                            <p className={styles.leadParagraph}>
                                We are pleased to submit this comprehensive proposal for the {rfp.title} project 
                                on behalf of {rfp.client}. Our solution demonstrates full compliance with the specified 
                                requirements while delivering exceptional value through our proven product portfolio and 
                                technical expertise.
                            </p>
                        )}
                        <h3>Project Overview</h3>
                        <p>
                            This proposal addresses the technical and commercial requirements outlined in your request 
                            for proposal dated {new Date().toLocaleDateString()}. Our team has conducted a thorough 
                            analysis of your specifications and matched them against our extensive product catalog to 
                            identify optimal solutions.
                        </p>
                        <h3>Key Highlights</h3>
                        <ul className={styles.bulletList}>
                            {proposalData && proposalData.technicalItems && proposalData.technicalItems.length > 0 ? (
                                <>
                                    <li>{proposalData.technicalItems.length} technical solutions identified</li>
                                    <li>Total project cost: ${proposalData.total || 'TBD'}</li>
                                    <li>Full technical compliance with specified requirements</li>
                                    <li>30-day proposal validity period</li>
                                </>
                            ) : (
                                <>
                                    <li>Comprehensive technical analysis completed</li>
                                    <li>Total project cost: ${proposalData?.total || 'TBD'}</li>
                                    <li>Full technical compliance with industry standards</li>
                                    <li>30-day proposal validity period</li>
                                </>
                            )}
                        </ul>
                    </div>
                );
            
            case 'technical':
                // Try to use parsed section first
                if (parsedSections['Technical Solution'] || parsedSections['Technical Response']) {
                    return (
                        <div className={styles.tabContent}>
                            {renderMarkdown(parsedSections['Technical Solution'] || parsedSections['Technical Response'])}
                        </div>
                    );
                }
                return (
                    <div className={styles.tabContent}>
                        <h2>Technical Response</h2>
                        <p>
                            Based on our automated analysis of your technical requirements, we propose the following 
                            solutions from our qualified vendor partners:
                        </p>
                        {proposalData && proposalData.technicalItems && proposalData.technicalItems.length > 0 ? (
                            <div className={styles.technicalItems}>
                                {proposalData.technicalItems.map((item, i) => (
                                    <div key={i} className={styles.technicalItem}>
                                        <div className={styles.itemHeader}>
                                            <h3>{item.item}</h3>
                                            <div className={styles.specMatch}>
                                                <span className={styles.matchLabel}>Spec Match:</span>
                                                <span className={`${styles.matchBadge} ${
                                                    parseInt(item.match) >= 80 ? styles.matchHigh :
                                                    parseInt(item.match) >= 50 ? styles.matchMedium :
                                                    styles.matchLow
                                                }`}>
                                                    {item.match}
                                                </span>
                                            </div>
                                        </div>
                                        <div className={styles.itemDetails}>
                                            <p><strong>Recommended SKU:</strong> {item.sku}</p>
                                            <p className={styles.reasoning}><strong>Reasoning:</strong> {item.reasoning}</p>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        ) : (
                            <table className={styles.techTable}>
                                <thead>
                                    <tr>
                                        <th>Item No.</th>
                                        <th>Requirement</th>
                                        <th>Proposed Solution</th>
                                        <th>Specification</th>
                                        <th>Confidence</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {rfp.requirements && rfp.requirements.length > 0 ? rfp.requirements.map((req, i) => (
                                        <tr key={i}>
                                            <td className={styles.itemNo}>{i + 1}</td>
                                            <td>{req.item_name || req.item || req.description}</td>
                                            <td>{req.product_sku || 'OEM Equivalent Product'}</td>
                                            <td>{req.spec || 'As specified'}</td>
                                            <td><span className={styles.confidenceBadge}>{req.spec_match_confidence || '98%'}</span></td>
                                        </tr>
                                    )) : (
                                        <tr>
                                            <td colSpan="5" style={{textAlign: 'center'}}>No requirements data available</td>
                                        </tr>
                                    )}
                                </tbody>
                            </table>
                        )}
                        <h3>Compliance Statement</h3>
                        <p>
                            All proposed products meet or exceed the technical specifications outlined in your RFP. 
                            Detailed datasheets and compliance certifications are available upon request.
                        </p>
                    </div>
                );
            
            case 'pricing':
                // Try to use parsed section first
                if (parsedSections['Commercial Proposal'] || parsedSections['Pricing']) {
                    return (
                        <div className={styles.tabContent}>
                            {renderMarkdown(parsedSections['Commercial Proposal'] || parsedSections['Pricing'])}
                        </div>
                    );
                }
                return (
                    <div className={styles.tabContent}>
                        <h2>Commercial Proposal</h2>
                        <p>
                            The following pricing structure reflects current market rates and includes volume-based 
                            discounts where applicable.
                        </p>
                        <table className={styles.pricingTable}>
                            <thead>
                                <tr>
                                    <th>Description</th>
                                    <th>Qty</th>
                                    <th>Unit Price</th>
                                    <th>Total</th>
                                </tr>
                            </thead>
                            <tbody>
                                {proposalData && proposalData.commercialItems && proposalData.commercialItems.length > 0 ? (
                                    <>
                                        {proposalData.commercialItems.map((item, i) => (
                                            <tr key={i} className={
                                                item.description.includes('TOTAL') ? styles.totalRow :
                                                item.description.includes('Testing') ? styles.testingRow :
                                                ''
                                            }>
                                                <td>{item.description}</td>
                                                <td>{item.qty}</td>
                                                <td>{item.unitPrice}</td>
                                                <td>{item.total}</td>
                                            </tr>
                                        ))}
                                    </>
                                ) : (
                                    <>
                                        {rfp.requirements && rfp.requirements.length > 0 ? rfp.requirements.map((req, i) => (
                                            <tr key={i}>
                                                <td>{req.item_name || req.item || req.description}</td>
                                                <td>1</td>
                                                <td>$0.00</td>
                                                <td>$0.00</td>
                                            </tr>
                                        )) : (
                                            <tr>
                                                <td colSpan="4" style={{textAlign: 'center'}}>No pricing data available</td>
                                            </tr>
                                        )}
                                        <tr className={styles.totalRow}>
                                            <td colSpan={3}><strong>Grand Total (excl. tax)</strong></td>
                                            <td><strong>${proposalData?.total || '0.00'}</strong></td>
                                        </tr>
                                    </>
                                )}
                            </tbody>
                        </table>
                        <h3>Payment Terms</h3>
                        <p>Net 30 days from invoice date. Standard delivery terms apply (Ex Works).</p>
                    </div>
                );
            
            case 'full':
                return (
                    <div className={styles.tabContent}>
                        <h2>Full Proposal</h2>
                        {markdownContent ? (
                            <div className={styles.markdownContent}>
                                {renderMarkdown(markdownContent)}
                            </div>
                        ) : (
                            <p>Full proposal content not available. Please try downloading the proposal.</p>
                        )}
                    </div>
                );
            
            default:
                return null;
        }
    };

    return (
        <div className={styles.container}>
            {/* Action Bar */}
            <div className={styles.actionBar}>
                <button onClick={() => navigate('/')} className={styles.backButton}>
                    <ArrowLeft size={18} />
                    <span>Back to Dashboard</span>
                </button>
                <div className={styles.actions}>
                    <button className={styles.primaryButton} onClick={handleDownloadProposal}>
                        <Download size={16} />
                        <span>Download Proposal</span>
                    </button>
                </div>
            </div>

            {/* Document Header */}
            <div className={styles.docHeader}>
                <div className={styles.docMeta}>
                    <h1>{rfp.title}</h1>
                    <div className={styles.metaRow}>
                        <span><strong>Client:</strong> {rfp.client}</span>
                        <span><strong>RFP ID:</strong> {rfp.id.toUpperCase()}</span>
                        <span><strong>Date:</strong> {new Date().toLocaleDateString()}</span>
                    </div>
                </div>
                <div className={styles.statusBadge}>
                    <CheckCircle size={16} />
                    <span>Ready for Review</span>
                </div>
            </div>

            {/* Tab Navigation */}
            <div className={styles.tabNav}>
                {tabs.map(tab => (
                    <button
                        key={tab.id}
                        className={`${styles.tab} ${activeTab === tab.id ? styles.activeTab : ''}`}
                        onClick={() => setActiveTab(tab.id)}
                    >
                        <tab.icon size={16} />
                        <span>{tab.label}</span>
                    </button>
                ))}
            </div>

            {/* Document Content */}
            <div className={styles.documentWrapper}>
                <div className={styles.document}>
                    {renderTabContent()}
                </div>
            </div>
        </div>
    );
};

export default FinalResponse;

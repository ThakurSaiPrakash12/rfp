import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Globe, CheckCircle, FileText, Upload, Zap, Target, Users, Building2, TrendingUp, Shield, Clock, Plus, Loader } from 'lucide-react';
import DarkVeil from '../components/backgrounds/DarkVeil';
import monitorImage from '../assets/monitor.png';
import ScrollFloat from '../components/animations/ScrollFloat';
import { submitRFPUrl, submitRFPFile } from '../services/api';

const Home = () => {
    const navigate = useNavigate();
    const [url, setUrl] = useState('');
    const [selectedFile, setSelectedFile] = useState(null);
    const [error, setError] = useState('');
    const [isSubmitting, setIsSubmitting] = useState(false);

    const handleLaunch = async (e) => {
        e.preventDefault();
        
        // Validate that either URL or file is provided
        if (!url && !selectedFile) {
            setError('Please enter a URL or upload a file to proceed');
            return;
        }
        
        // Clear error and start submission
        setError('');
        setIsSubmitting(true);
        
        try {
            let response;
            
            if (url) {
                // Submit URL to backend
                response = await submitRFPUrl(url);
            } else if (selectedFile) {
                // Submit file to backend
                response = await submitRFPFile(selectedFile);
            }
            
            // Navigate to processing page with job ID
            navigate('/processing', { state: { jobId: response.job_id, source: url || selectedFile.name } });
        } catch (err) {
            console.error('Submission error:', err);
            setError(err.message || 'Failed to submit RFP. Please try again.');
        } finally {
            setIsSubmitting(false);
        }
    };

    const handleFileUpload = async (e) => {
        const file = e.target.files[0];
        if (file) {
            setSelectedFile(file);
            setError('');
            setIsSubmitting(true);
            
            try {
                // Submit file to backend immediately
                const response = await submitRFPFile(file);
                navigate('/processing', { state: { jobId: response.job_id, source: file.name } });
            } catch (err) {
                console.error('File upload error:', err);
                setError(err.message || 'Failed to upload file. Please try again.');
                setIsSubmitting(false);
            }
        }
    };
    
    const handleUrlChange = (e) => {
        setUrl(e.target.value);
        if (e.target.value) {
            setError(''); // Clear error when user starts typing
        }
    };

    const valueProps = [
        { icon: Zap, title: 'Lightning Fast', description: 'Process RFPs in minutes, not hours' },
        { icon: Target, title: 'Precise Matching', description: 'Intelligent product matching' },
        { icon: CheckCircle, title: 'Quality Assured', description: 'Accurate pricing calculations' }
    ];

    const howItWorks = [
        { step: '1', title: 'Upload or Link', description: 'Provide RFP document or portal URL' },
        { step: '2', title: 'Automated Analysis', description: 'Parsing and product matching' },
        { step: '3', title: 'Get Response', description: 'Download complete proposal response' }
    ];

    const features = [
        { icon: FileText, title: 'Document Analysis', description: 'Extract requirements from any format' },
        { icon: Clock, title: 'Real-time Processing', description: 'Track progress as it happens' },
        { icon: Target, title: 'Smart Matching', description: 'Match products to requirements' },
        { icon: TrendingUp, title: 'Pricing Engine', description: 'Automated cost calculations' }
    ];

    const useCases = [
        { icon: Building2, title: 'Enterprises', description: 'Handle multiple RFPs simultaneously' },
        { icon: Users, title: 'Sales Teams', description: 'Accelerate proposal turnaround' },
        { icon: Shield, title: 'Procurement', description: 'Standardize response quality' }
    ];



    return (
        <>
            {/* Hero Section with DarkVeil Background */}
            <div className="relative min-h-screen overflow-hidden">
                {/* Animated DarkVeil Background - Only for Hero */}
                <div className="pointer-events-none absolute inset-0 z-0">
                    <DarkVeil 
                        hueShift={0}
                        noiseIntensity={0.02}
                        scanlineIntensity={0}
                        speed={0.5}
                        scanlineFrequency={0}
                        warpAmount={0.5}
                        resolutionScale={1}
                    />
                </div>

                {/* Background with gradient and noise */}
                <div className="pointer-events-none absolute inset-0 z-0">
                    <div className="absolute inset-0 bg-gradient-to-br from-blue-950/10 via-purple-950/5 to-background opacity-30" />
                    <div className="absolute inset-0 opacity-[0.01]" style={{
                        backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 400 400' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noiseFilter'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noiseFilter)'/%3E%3C/svg%3E")`,
                    }} />
                </div>

                <div className="relative z-10 mx-auto max-w-7xl px-6 py-20 lg:py-28">
                {/* Hero Section - Two Column Layout */}
                <div className="grid gap-16 lg:grid-cols-2 lg:gap-20">
                    {/* Left Column: Content */}
                    <div className="flex flex-col justify-center space-y-8">
                        {/* Badge */}
                        <div className="inline-flex w-fit items-center gap-2 rounded-full border border-blue-500/20 bg-blue-500/10 px-4 py-1.5 text-sm font-medium text-blue-400">
                            <div className="h-1.5 w-1.5 rounded-full bg-blue-400" />
                            <span>Automated RFP Processing</span>
                        </div>

                        {/* Heading */}
                        <div className="space-y-6">
                            <h1 className="text-5xl font-bold leading-[1.1] tracking-tight text-white lg:text-6xl">
                                RFP Response<br />
                                Management System
                            </h1>
                            
                            {/* Subheading */}
                            <p className="text-2xl font-semibold leading-[1.3] text-gray-300">
                                Win more bids. Respond faster. Eliminate manual work.
                            </p>
                        </div>

                        {/* Description */}
                        <p className="text-lg leading-[1.7] text-gray-400">
                            Automate RFP analysis, response generation, pricing alignment, and compliance checks — all in one secure platform.
                        </p>

                        {/* CTA Area */}
                        <div className="space-y-4">
                            {/* Input Field with Upload Icon */}
                            <div className="flex items-center gap-3">
                                <div className="relative flex-1">
                                    <div className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500 transition-colors duration-200">
                                        <FileText size={20} strokeWidth={2} />
                                    </div>
                                    <input
                                        type="text"
                                        value={url}
                                        onChange={handleUrlChange}
                                        placeholder="Paste RFP URL here..."
                                        className={`h-14 w-full rounded-xl border ${error ? 'border-red-500/50' : 'border-white/10'} bg-white/5 pl-12 pr-4 text-base text-white placeholder:text-gray-500 backdrop-blur-sm transition-all duration-200 focus:border-blue-500/50 focus:outline-none focus:ring-2 focus:ring-blue-500/20`}
                                    />
                                </div>
                                <button
                                    onClick={() => document.getElementById('file-upload')?.click()}
                                    className="flex h-14 w-14 items-center justify-center rounded-xl border border-white/10 bg-white/5 text-gray-400 transition-all duration-200 hover:border-blue-500/50 hover:bg-blue-500/10 hover:text-blue-400"
                                    title="Upload RFP Document"
                                >
                                    <Plus size={24} strokeWidth={2} />
                                </button>
                                <input
                                    type="file"
                                    id="file-upload"
                                    className="hidden"
                                    onChange={handleFileUpload}
                                    accept=".pdf,.xls,.xlsx"
                                />
                            </div>

                            {/* Error Message */}
                            {error && (
                                <div className="flex items-center gap-2 rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-400">
                                    <Shield size={16} strokeWidth={2} />
                                    <span>{error}</span>
                                </div>
                            )}

                            {/* Process Button */}
                            <button 
                                onClick={handleLaunch}
                                disabled={isSubmitting}
                                className="flex h-12 items-center justify-center gap-2 rounded-lg bg-blue-600 px-6 text-sm font-semibold text-white transition-all duration-200 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
                            >
                                {isSubmitting ? (
                                    <>
                                        <Loader size={16} strokeWidth={2} className="animate-spin" />
                                        Processing...
                                    </>
                                ) : (
                                    <>
                                        Process an RFP
                                        <ArrowRight size={16} strokeWidth={2} />
                                    </>
                                )}
                            </button>
                        </div>
                    </div>

                    {/* Right Column: Dashboard Image */}
                    <div className="relative lg:pl-8">
                        <div className="rounded-2xl border border-white/20 shadow-2xl shadow-blue-500/10">
                            <img 
                                src={monitorImage} 
                                alt="RFP Processing Dashboard"
                                className="w-full h-auto rounded-2xl"
                            />
                        </div>
                    </div>
                </div>
            </div>
            </div>

            {/* Rest of Content - Dark Theme Background */}
            <div className="bg-background">
                <div className="mx-auto max-w-7xl px-6 py-20 lg:py-32">
                    {/* Section Separator */}
                    <div className="mb-24 h-px bg-gradient-to-r from-transparent via-white/20 to-transparent" />

                    {/* Value Proposition Cards */}
                <section className="space-y-12">
                    <div className="grid gap-4 sm:grid-cols-3">
                        {/* Card 1: Fast */}
                        <div className="group rounded-2xl border border-white/20 bg-white/[0.06] p-8 backdrop-blur-sm transition-all duration-300 hover:-translate-y-2 hover:border-white/30">
                            <div className="mb-6 flex h-14 w-14 items-center justify-center rounded-xl bg-blue-600/20 border border-blue-500/20">
                                <Zap size={28} strokeWidth={2} className="text-blue-400" />
                            </div>
                            <h3 className="mb-4 text-2xl font-bold text-white">Lightning Fast</h3>
                            <p className="mb-4 text-base leading-[1.7] text-gray-300">
                                Process complex RFPs in minutes instead of hours with our automated system.
                            </p>
                            <ul className="space-y-2">
                                <li className="flex items-start gap-2 text-sm text-gray-400">
                                    <CheckCircle size={16} className="mt-0.5 shrink-0 text-blue-400" />
                                    <span>70% faster response time</span>
                                </li>
                                <li className="flex items-start gap-2 text-sm text-gray-400">
                                    <CheckCircle size={16} className="mt-0.5 shrink-0 text-blue-400" />
                                    <span>Real-time progress tracking</span>
                                </li>
                                <li className="flex items-start gap-2 text-sm text-gray-400">
                                    <CheckCircle size={16} className="mt-0.5 shrink-0 text-blue-400" />
                                    <span>Instant document parsing</span>
                                </li>
                            </ul>
                        </div>

                        {/* Card 2: Accurate */}
                        <div className="group rounded-2xl border border-white/20 bg-white/[0.06] p-8 backdrop-blur-sm transition-all duration-300 hover:-translate-y-2 hover:border-white/30">
                            <div className="mb-6 flex h-14 w-14 items-center justify-center rounded-xl bg-green-600/20 border border-green-500/20">
                                <Target size={28} strokeWidth={2} className="text-green-400" />
                            </div>
                            <h3 className="mb-4 text-2xl font-bold text-white">Highly Accurate</h3>
                            <p className="mb-4 text-base leading-[1.7] text-gray-300">
                                Leverage intelligent algorithms to ensure precise matching and error-free responses.
                            </p>
                            <ul className="space-y-2">
                                <li className="flex items-start gap-2 text-sm text-gray-400">
                                    <CheckCircle size={16} className="mt-0.5 shrink-0 text-green-400" />
                                    <span>Smart content matching</span>
                                </li>
                                <li className="flex items-start gap-2 text-sm text-gray-400">
                                    <CheckCircle size={16} className="mt-0.5 shrink-0 text-green-400" />
                                    <span>Historical data integration</span>
                                </li>
                                <li className="flex items-start gap-2 text-sm text-gray-400">
                                    <CheckCircle size={16} className="mt-0.5 shrink-0 text-green-400" />
                                    <span>Automated quality checks</span>
                                </li>
                            </ul>
                        </div>

                        {/* Card 3: Compliant */}
                        <div className="group rounded-2xl border border-white/20 bg-white/[0.06] p-8 backdrop-blur-sm transition-all duration-300 hover:-translate-y-2 hover:border-white/30">
                            <div className="mb-6 flex h-14 w-14 items-center justify-center rounded-xl bg-purple-600/20 border border-purple-500/20">
                                <Shield size={28} strokeWidth={2} className="text-purple-400" />
                            </div>
                            <h3 className="mb-4 text-2xl font-bold text-white">Fully Compliant</h3>
                            <p className="mb-4 text-base leading-[1.7] text-gray-300">
                                Stay compliant with industry standards and regulations through automated validation.
                            </p>
                            <ul className="space-y-2">
                                <li className="flex items-start gap-2 text-sm text-gray-400">
                                    <CheckCircle size={16} className="mt-0.5 shrink-0 text-purple-400" />
                                    <span>Built-in compliance checks</span>
                                </li>
                                <li className="flex items-start gap-2 text-sm text-gray-400">
                                    <CheckCircle size={16} className="mt-0.5 shrink-0 text-purple-400" />
                                    <span>Automatic scoring system</span>
                                </li>
                                <li className="flex items-start gap-2 text-sm text-gray-400">
                                    <CheckCircle size={16} className="mt-0.5 shrink-0 text-purple-400" />
                                    <span>Regulatory requirement validation</span>
                                </li>
                            </ul>
                        </div>
                    </div>
                </section>

                {/* Section Separator */}
                <div className="my-32 h-px bg-gradient-to-r from-transparent via-white/20 to-transparent" />

                {/* How It Works */}
                <section className="space-y-16">
                    <div className="text-center">
                        <ScrollFloat
                            animationDuration={1}
                            ease="back.inOut(2)"
                            scrollStart="center bottom+=50%"
                            scrollEnd="bottom bottom-=40%"
                            stagger={0.03}
                            containerClassName="my-0"
                            textClassName="text-3xl font-bold leading-[1.2] tracking-tight text-white"
                        >
                            How It Works
                        </ScrollFloat>
                    </div>
                    
                    <div className="relative">
                        {/* Connecting Line - Hidden on mobile, visible on desktop */}
                        <div className="absolute left-0 right-0 top-8 hidden h-[2px] bg-gradient-to-r from-transparent via-white/20 to-transparent lg:block" />
                        
                        {/* Steps */}
                        <div className="grid gap-12 lg:grid-cols-3 lg:gap-8">
                            {/* Step 1: Upload RFP */}
                            <div className="relative flex flex-col items-center text-center">
                                <div className="relative z-10 mb-6 flex h-16 w-16 items-center justify-center rounded-full border-2 border-blue-500 bg-[#020617] text-xl font-bold text-blue-400">
                                    1
                                </div>
                                <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-blue-600/10">
                                    <Upload size={24} strokeWidth={2} className="text-blue-400" />
                                </div>
                                <h3 className="mb-2 text-xl font-semibold text-white">Upload RFP</h3>
                                <p className="text-sm text-gray-400">Drop your document or paste a URL to begin</p>
                            </div>

                            {/* Step 2: Analyze Sections */}
                            <div className="relative flex flex-col items-center text-center">
                                <div className="relative z-10 mb-6 flex h-16 w-16 items-center justify-center rounded-full border-2 border-blue-500 bg-[#020617] text-xl font-bold text-blue-400">
                                    2
                                </div>
                                <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-green-600/10">
                                    <FileText size={24} strokeWidth={2} className="text-green-400" />
                                </div>
                                <h3 className="mb-2 text-xl font-semibold text-white">Analyze Sections</h3>
                                <p className="text-sm text-gray-400">System extracts requirements and matches content</p>
                            </div>

                            {/* Step 3: Generate Responses */}
                            <div className="relative flex flex-col items-center text-center">
                                <div className="relative z-10 mb-6 flex h-16 w-16 items-center justify-center rounded-full border-2 border-blue-500 bg-[#020617] text-xl font-bold text-blue-400">
                                    3
                                </div>
                                <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-purple-600/10">
                                    <CheckCircle size={24} strokeWidth={2} className="text-purple-400" />
                                </div>
                                <h3 className="mb-2 text-xl font-semibold text-white">Generate Responses</h3>
                                <p className="text-sm text-gray-400">Download complete proposal with accurate pricing</p>
                            </div>
                        </div>
                    </div>
                </section>

                {/* Section Separator */}
                <div className="my-32 h-px bg-gradient-to-r from-transparent via-white/20 to-transparent" />

                {/* Features Grid */}
                <section className="space-y-16">
                    <div className="text-center">
                        <ScrollFloat
                            animationDuration={1}
                            ease="back.inOut(2)"
                            scrollStart="center bottom+=50%"
                            scrollEnd="bottom bottom-=40%"
                            stagger={0.03}
                            containerClassName="my-0"
                            textClassName="text-3xl font-bold leading-[1.2] tracking-tight text-white"
                        >
                            Features
                        </ScrollFloat>
                    </div>
                    
                    <div className="grid gap-x-16 gap-y-12 lg:grid-cols-2">
                        {/* Feature 1: Smart Section Detection */}
                        <div className="flex gap-4">
                            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-blue-600/10">
                                <Target size={20} strokeWidth={2} className="text-blue-400" />
                            </div>
                            <div>
                                <h3 className="mb-2 text-lg font-bold leading-[1.3] text-white">Smart Section Detection</h3>
                                <p className="text-sm leading-[1.7] text-gray-400">
                                    Automatically identify and categorize RFP sections for faster processing
                                </p>
                            </div>
                        </div>

                        {/* Feature 2: Response Autofill */}
                        <div className="flex gap-4">
                            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-green-600/10">
                                <Zap size={20} strokeWidth={2} className="text-green-400" />
                            </div>
                            <div>
                                <h3 className="mb-2 text-lg font-bold text-white">Response Autofill</h3>
                                <p className="text-sm leading-relaxed text-gray-400">
                                    Pull relevant answers from your content library instantly
                                </p>
                            </div>
                        </div>

                        {/* Feature 3: Pricing Alignment */}
                        <div className="flex gap-4">
                            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-purple-600/10">
                                <TrendingUp size={20} strokeWidth={2} className="text-purple-400" />
                            </div>
                            <div>
                                <h3 className="mb-2 text-lg font-bold text-white">Pricing Alignment</h3>
                                <p className="text-sm leading-relaxed text-gray-400">
                                    Match pricing models to requirements with accuracy checks
                                </p>
                            </div>
                        </div>

                        {/* Feature 4: Knowledge Reuse */}
                        <div className="flex gap-4">
                            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-cyan-600/10">
                                <FileText size={20} strokeWidth={2} className="text-cyan-400" />
                            </div>
                            <div>
                                <h3 className="mb-2 text-lg font-bold text-white">Knowledge Reuse</h3>
                                <p className="text-sm leading-relaxed text-gray-400">
                                    Leverage past proposals to maintain consistency across bids
                                </p>
                            </div>
                        </div>

                        {/* Feature 5: Review Mode */}
                        <div className="flex gap-4">
                            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-orange-600/10">
                                <CheckCircle size={20} strokeWidth={2} className="text-orange-400" />
                            </div>
                            <div>
                                <h3 className="mb-2 text-lg font-bold text-white">Review Mode</h3>
                                <p className="text-sm leading-relaxed text-gray-400">
                                    Collaborative review workflow with comments and approvals
                                </p>
                            </div>
                        </div>

                        {/* Feature 6: Export Ready */}
                        <div className="flex gap-4">
                            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-pink-600/10">
                                <Upload size={20} strokeWidth={2} className="text-pink-400" />
                            </div>
                            <div>
                                <h3 className="mb-2 text-lg font-bold text-white">Export Ready</h3>
                                <p className="text-sm leading-relaxed text-gray-400">
                                    Download in Excel, Word, or PDF format with one click
                                </p>
                            </div>
                        </div>
                    </div>
                </section>

                {/* Old Key Features Grid */}
                <section className="mt-32" style={{ display: 'none' }}>
                    <h2 className="mb-12 text-center text-3xl font-bold tracking-tight text-foreground">Key Features</h2>
                    <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
                        {features.map((feature, index) => (
                            <div 
                                key={index} 
                                className="group space-y-3 rounded-xl border border-white/10 bg-white/[0.02] p-6 backdrop-blur-sm transition-all hover:-translate-y-1 hover:border-white/20 hover:bg-white/[0.04]"
                            >
                                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-secondary/10 text-secondary">
                                    <feature.icon size={20} strokeWidth={2} />
                                </div>
                                <h3 className="text-base font-semibold text-foreground">{feature.title}</h3>
                                <p className="text-sm leading-relaxed text-muted-foreground">{feature.description}</p>
                            </div>
                        ))}
                    </div>
                </section>

                {/* Use Cases */}
                <section className="mt-32 text-center">
                    <h2 className="mb-12 text-3xl font-bold tracking-tight text-foreground">Who It's For</h2>
                    <div className="grid gap-8 sm:grid-cols-3">
                        {useCases.map((useCase, index) => (
                            <div key={index} className="group space-y-4">
                                <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-gradient-to-br from-primary/20 to-secondary/20 text-primary">
                                    <useCase.icon size={28} strokeWidth={2} />
                                </div>
                                <h3 className="text-xl font-semibold text-foreground">{useCase.title}</h3>
                                <p className="text-sm leading-relaxed text-muted-foreground">{useCase.description}</p>
                            </div>
                        ))}
                    </div>
                </section>

                </div>
            </div>

            {/* Contact Us Footer */}
            <footer id="contact" className="border-t border-white/10 bg-[#020617]">
                <div className="mx-auto max-w-7xl px-6 py-16 lg:py-20">
                    <div className="mb-12 text-center">
                        <h2 className="mb-3 text-3xl font-bold leading-[1.2] tracking-tight text-white lg:text-4xl">
                            Contact Us
                        </h2>
                        <p className="text-base leading-[1.6] text-gray-400">
                            Get in touch with our team to learn more about our RFP processing solutions
                        </p>
                    </div>

                    {/* Contact Form */}
                    <form className="mx-auto max-w-2xl space-y-6">
                        {/* Name Field */}
                        <div>
                            <label htmlFor="name" className="mb-2 block text-sm font-medium text-gray-300">
                                Name
                            </label>
                            <input
                                type="text"
                                id="name"
                                placeholder="Your full name"
                                className="h-12 w-full rounded-lg border border-white/20 bg-white/[0.05] px-4 text-base text-white placeholder:text-gray-500 transition-all duration-200 focus:border-blue-500/50 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                            />
                        </div>

                        {/* Email Field */}
                        <div>
                            <label htmlFor="email" className="mb-2 block text-sm font-medium text-gray-300">
                                Email
                            </label>
                            <input
                                type="email"
                                id="email"
                                placeholder="your.email@company.com"
                                className="h-12 w-full rounded-lg border border-white/20 bg-white/[0.05] px-4 text-base text-white placeholder:text-gray-500 transition-all duration-200 focus:border-blue-500/50 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                            />
                        </div>

                        {/* Message Field */}
                        <div>
                            <label htmlFor="message" className="mb-2 block text-sm font-medium text-gray-300">
                                Message
                            </label>
                            <textarea
                                id="message"
                                rows="5"
                                placeholder="Tell us about your RFP processing needs..."
                                className="w-full rounded-lg border border-white/20 bg-white/[0.05] px-4 py-3 text-base text-white placeholder:text-gray-500 transition-all duration-200 focus:border-blue-500/50 focus:outline-none focus:ring-2 focus:ring-blue-500/20 resize-none"
                            />
                        </div>

                        {/* Submit Button */}
                        <button
                            type="submit"
                            className="flex h-12 w-full items-center justify-center gap-2 rounded-lg bg-blue-600 px-6 text-base font-semibold text-white transition-all duration-200 hover:bg-blue-700"
                        >
                            Send Message
                            <ArrowRight size={18} strokeWidth={2} />
                        </button>
                    </form>

                    {/* Footer Bottom */}
                    <div className="mt-16 border-t border-white/10 pt-8 text-center">
                        <p className="text-sm text-gray-400">
                            © 2025 RFP Processing System. All rights reserved.
                        </p>
                    </div>
                </div>
            </footer>
        </>
    );
};

export default Home;

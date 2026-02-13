/**
 * API Service for RFP Response System
 * Handles all communication with the backend server
 */

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

/**
 * Submit an RFP URL for processing by starting the runner
 * @param {string} url - The URL of the RFP document
 * @returns {Promise<{status: string, pid: number, message: string}>}
 */
export async function submitRFPUrl(url) {
    try {
        // Start the RFP processing runner with the provided URL
        const response = await fetch(`${API_BASE_URL}/api/control/start`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                urls: [url]
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to start RFP processing');
        }

        const result = await response.json();
        
        // Return job_id format expected by frontend (use timestamp as ID)
        return {
            job_id: `rfp-${Date.now()}`,
            status: result.status,
            message: result.message || 'RFP processing started',
            pid: result.pid
        };
    } catch (error) {
        console.error('Error submitting RFP URL:', error);
        throw error;
    }
}

/**
 * Submit an RFP file for processing
 * @param {File} file - The RFP document file
 * @returns {Promise<{job_id: string, status: string, message: string}>}
 */
export async function submitRFPFile(file) {
    try {
        // For now, just start the runner (file upload not yet implemented in backend)
        const response = await fetch(`${API_BASE_URL}/api/control/start`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to start RFP processing');
        }

        const result = await response.json();
        return {
            job_id: `rfp-${Date.now()}`,
            status: result.status,
            message: `Processing started for ${file.name}`,
            file_name: file.name
        };
    } catch (error) {
        console.error('Error submitting RFP file:', error);
        throw error;
    }
}

/**
 * Get the status of the RFP processing runner
 * @param {string} jobId - The job ID (not used with new API, kept for compatibility)
 * @returns {Promise<{status: string, is_running: boolean, pid: number}>}
 */
export async function getRFPStatus(jobId) {
    try {
        const response = await fetch(`${API_BASE_URL}/api/control/status`);

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to get runner status');
        }

        return await response.json();
    } catch (error) {
        console.error('Error getting runner status:', error);
        throw error;
    }
}

/**
 * Get all RFPs from the dashboard
 * @returns {Promise<{rfps: array, processing_status: object}>}
 */
export async function getAllRFPs() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/rfp/dashboard`);

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to get RFPs');
        }

        return await response.json();
    } catch (error) {
        console.error('Error getting RFPs:', error);
        throw error;
    }
}

/**
 * Get a specific RFP by ID
 * @param {string} rfpId - The RFP ID
 * @returns {Promise<object>}
 */
export async function getRFPResult(rfpId) {
    try {
        const response = await fetch(`${API_BASE_URL}/api/rfp/${rfpId}`);

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to get RFP details');
        }

        return await response.json();
    } catch (error) {
        console.error('Error getting RFP details:', error);
        throw error;
    }
}

/**
 * Get processing logs
 * @param {number} lines - Number of lines to retrieve
 * @returns {Promise<{lines: array, log_file: string}>}
 */
export async function getProcessingLogs(lines = 200) {
    try {
        const response = await fetch(`${API_BASE_URL}/api/control/logs?lines=${lines}`);

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to get logs');
        }

        return await response.json();
    } catch (error) {
        console.error('Error getting logs:', error);
        throw error;
    }
}

/**
 * Connect to WebSocket for real-time updates
 * @param {string} jobId - The job ID
 * @param {object} callbacks - Object with callback functions
 * @param {function} callbacks.onMessage - Called when a message is received
 * @param {function} callbacks.onError - Called when an error occurs
 * @param {function} callbacks.onClose - Called when connection closes
 * @returns {WebSocket} The WebSocket connection
 */
export function connectWebSocket(jobId, callbacks = {}) {
    const wsUrl = API_BASE_URL.replace('http', 'ws');
    const ws = new WebSocket(`${wsUrl}/ws/${jobId}`);

    ws.onopen = () => {
        console.log('WebSocket connected for job:', jobId);
        if (callbacks.onOpen) callbacks.onOpen();
    };

    ws.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            console.log('WebSocket message:', data);
            if (callbacks.onMessage) callbacks.onMessage(data);
        } catch (error) {
            console.error('Error parsing WebSocket message:', error);
        }
    };

    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        if (callbacks.onError) callbacks.onError(error);
    };

    ws.onclose = () => {
        console.log('WebSocket closed for job:', jobId);
        if (callbacks.onClose) callbacks.onClose();
    };

    return ws;
}

/**
 * Get final proposal markdown content
 * @returns {Promise<{content: string, exists: boolean, file: string}>}
 */
export async function getFinalProposal() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/proposal/final`);

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to get final proposal');
        }

        return await response.json();
    } catch (error) {
        console.error('Error getting final proposal:', error);
        throw error;
    }
}

/**
 * Health check
 * @returns {Promise<{status: string, timestamp: string}>}
 */
export async function healthCheck() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/health`);
        return await response.json();
    } catch (error) {
        console.error('Health check failed:', error);
        throw error;
    }
}

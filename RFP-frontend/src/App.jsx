import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/layout/Layout';
import Home from './pages/Home';
import AgentProcessing from './pages/AgentProcessing';
import FinalResponse from './pages/FinalResponse';
import History from './pages/History';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<Home />} />
          <Route path="/processing" element={<AgentProcessing />} />
          <Route path="/report" element={<FinalResponse />} />
          <Route path="/history" element={<History />} />
          <Route path="/settings" element={
            <div className="flex min-h-screen items-center justify-center">
              <div className="text-center">
                <h1 className="text-2xl font-bold text-foreground">Settings</h1>
                <p className="mt-2 text-muted-foreground">Coming Soon</p>
              </div>
            </div>
          } />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;

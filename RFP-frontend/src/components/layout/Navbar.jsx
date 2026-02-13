import React from 'react';
import { NavLink } from 'react-router-dom';
import { FileText, LayoutDashboard, History, Settings } from 'lucide-react';
import logo from '../../assets/logo.jpg';

const Navbar = () => {
    return (
        <nav className="fixed top-0 left-0 right-0 z-50 border-b border-white/10 bg-[#020617]">
            <div className="mx-auto max-w-7xl px-6">
                <div className="flex h-16 items-center justify-between">
                    {/* Left: Logo */}
                    <div className="flex items-center gap-3">
                        <img 
                            src={logo} 
                            alt="RFP Processing System" 
                            className="h-10 w-auto mix-blend-lighten"
                        />
                        <span className="text-sm font-semibold text-white">
                            RFP Processing System
                        </span>
                    </div>

                    {/* Center: Navigation Links */}
                    <div className="flex items-center gap-8">
                        <NavLink
                            to="/history"
                            className={({ isActive }) =>
                                `relative pb-1 text-sm font-medium transition-colors ${
                                    isActive
                                        ? 'text-white after:absolute after:bottom-0 after:left-0 after:right-0 after:h-[2px] after:bg-blue-500'
                                        : 'text-gray-400 hover:text-white'
                                }`
                            }
                        >
                            History
                        </NavLink>
                        <a
                            href="#contact"
                            className="relative pb-1 text-sm font-medium text-gray-400 transition-colors hover:text-white"
                        >
                            Contact Us
                        </a>
                    </div>
                </div>
            </div>
        </nav>
    );
};

export default Navbar;

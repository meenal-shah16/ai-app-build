import React, { useState, useEffect } from "react";
import "./App.css";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Generate a simple session ID for user plans
const getSessionId = () => {
  let sessionId = localStorage.getItem('career_session_id');
  if (!sessionId) {
    sessionId = 'user_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    localStorage.setItem('career_session_id', sessionId);
  }
  return sessionId;
};

// Navigation Component
const Navigation = ({ currentView, setCurrentView }) => (
  <nav className="bg-white shadow-sm border-b">
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
      <div className="flex justify-between h-16">
        <div className="flex">
          <div className="flex-shrink-0 flex items-center">
            <h1 className="text-2xl font-bold text-blue-600">Career Compass</h1>
          </div>
          <div className="hidden sm:ml-6 sm:flex sm:space-x-8">
            <button
              onClick={() => setCurrentView('home')}
              className={`inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium ${
                currentView === 'home'
                  ? 'border-blue-500 text-gray-900'
                  : 'border-transparent text-gray-500 hover:border-gray-300 hover:text-gray-700'
              }`}
            >
              Home
            </button>
            <button
              onClick={() => setCurrentView('dashboard')}
              className={`inline-flex items-center px-1 pt-1 border-b-2 text-sm font-medium ${
                currentView === 'dashboard'
                  ? 'border-blue-500 text-gray-900'
                  : 'border-transparent text-gray-500 hover:border-gray-300 hover:text-gray-700'
              }`}
            >
              Dashboard
            </button>
          </div>
        </div>
      </div>
    </div>
  </nav>
);

// Skill Chip Component
const SkillChip = ({ skill }) => {
  const levelColors = {
    entry: 'bg-green-100 text-green-800',
    mid: 'bg-yellow-100 text-yellow-800',
    advanced: 'bg-red-100 text-red-800'
  };

  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${levelColors[skill.level]}`}>
      {skill.name}
    </span>
  );
};

// Career Card Component
const CareerCard = ({ career, onViewDetails, onSavePlan, isSaved = false }) => (
  <div className="bg-white rounded-lg shadow-md border hover:shadow-lg transition-shadow p-6">
    <h3 className="text-xl font-semibold text-gray-900 mb-2">{career.title}</h3>
    <p className="text-gray-600 mb-4">{career.short_description}</p>
    
    {career.salary_range && (
      <p className="text-sm text-teal-600 font-medium mb-3">{career.salary_range}</p>
    )}
    
    <div className="mb-4">
      <p className="text-sm font-medium text-gray-700 mb-2">Top Skills:</p>
      <div className="flex flex-wrap gap-2">
        {career.top_skills?.slice(0, 3).map((skill, index) => (
          <SkillChip key={index} skill={skill} />
        ))}
      </div>
    </div>
    
    <div className="flex space-x-3">
      <button
        onClick={() => onViewDetails(career.id)}
        className="flex-1 bg-blue-600 text-white px-4 py-2 rounded-md text-sm font-medium hover:bg-blue-700 transition-colors"
      >
        View Details
      </button>
      {!isSaved && (
        <button
          onClick={() => onSavePlan(career.id)}
          className="flex-1 bg-teal-600 text-white px-4 py-2 rounded-md text-sm font-medium hover:bg-teal-700 transition-colors"
        >
          Save Plan
        </button>
      )}
    </div>
  </div>
);

// Search Component
const SearchSection = ({ searchTerm, setSearchTerm, onSearch, isSearching }) => (
  <div className="text-center py-16 bg-gradient-to-r from-blue-50 to-teal-50">
    <h1 className="text-4xl font-bold text-gray-900 mb-4">Find Your Perfect Career Path</h1>
    <p className="text-xl text-gray-600 mb-8">Discover opportunities that match your skills and interests</p>
    
    <div className="max-w-2xl mx-auto">
      <div className="flex rounded-lg shadow-lg">
        <input
          type="text"
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          placeholder="Enter a skill or career (e.g., 'data analyst', 'Python')"
          className="flex-1 px-6 py-4 text-lg border-0 rounded-l-lg focus:ring-2 focus:ring-blue-500 focus:outline-none"
          onKeyPress={(e) => e.key === 'Enter' && onSearch()}
        />
        <button
          onClick={onSearch}
          disabled={isSearching || !searchTerm.trim()}
          className="bg-blue-600 text-white px-8 py-4 rounded-r-lg font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {isSearching ? 'Searching...' : 'Search'}
        </button>
      </div>
    </div>
  </div>
);

// Career Details Modal
const CareerDetailsModal = ({ career, onClose, onSavePlan, onFeedback }) => {
  if (!career) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-lg shadow-xl max-w-4xl w-full max-h-screen overflow-y-auto">
        <div className="p-6">
          <div className="flex justify-between items-start mb-6">
            <div>
              <h2 className="text-3xl font-bold text-gray-900 mb-2">{career.title}</h2>
              {career.salary_range && (
                <p className="text-lg text-teal-600 font-medium">{career.salary_range}</p>
              )}
              {career.growth_outlook && (
                <p className="text-sm text-gray-600">{career.growth_outlook}</p>
              )}
            </div>
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-gray-600 text-2xl"
            >
              ×
            </button>
          </div>

          <div className="mb-6">
            <h3 className="text-xl font-semibold mb-3">About This Career</h3>
            <p className="text-gray-700 leading-relaxed">{career.full_description}</p>
          </div>

          {/* Skills by Level */}
          <div className="mb-6">
            <h3 className="text-xl font-semibold mb-4">Required Skills</h3>
            {Object.entries(career.skills || {}).map(([level, skills]) => (
              <div key={level} className="mb-4">
                <h4 className="text-lg font-medium capitalize mb-2 text-gray-800">{level} Level</h4>
                <div className="flex flex-wrap gap-2">
                  {skills.map((skill, index) => (
                    <SkillChip key={index} skill={skill} />
                  ))}
                </div>
              </div>
            ))}
          </div>

          {/* Learning Resources */}
          {career.learning_resources?.length > 0 && (
            <div className="mb-6">
              <h3 className="text-xl font-semibold mb-4">Learning Resources</h3>
              <div className="grid md:grid-cols-2 gap-4">
                {career.learning_resources.map((resource, index) => (
                  <div key={index} className="border rounded-lg p-4 hover:shadow-md transition-shadow">
                    <div className="flex items-start justify-between mb-2">
                      <h4 className="font-medium text-gray-900">{resource.title}</h4>
                      {resource.provider_logo && (
                        <img src={resource.provider_logo} alt={resource.provider} className="w-6 h-6" />
                      )}
                    </div>
                    <p className="text-sm text-gray-600 mb-2">{resource.provider}</p>
                    <div className="flex justify-between items-center text-sm text-gray-500">
                      <span>{resource.duration}</span>
                      <span>{resource.cost}</span>
                    </div>
                    <a
                      href={resource.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-blue-600 hover:text-blue-800 text-sm mt-2 inline-block"
                    >
                      Learn More →
                    </a>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Action Steps */}
          {career.action_steps?.length > 0 && (
            <div className="mb-6">
              <h3 className="text-xl font-semibold mb-4">Getting Started</h3>
              <div className="space-y-4">
                {career.action_steps
                  .sort((a, b) => a.order - b.order)
                  .map((step, index) => (
                    <div key={index} className="flex items-start space-x-4 p-4 bg-gray-50 rounded-lg">
                      <div className="flex-shrink-0 w-8 h-8 bg-blue-600 text-white rounded-full flex items-center justify-center text-sm font-medium">
                        {step.order}
                      </div>
                      <div>
                        <h4 className="font-medium text-gray-900 mb-1">{step.title}</h4>
                        <p className="text-gray-600 mb-2">{step.description}</p>
                        <span className="text-sm text-teal-600 font-medium">{step.duration}</span>
                      </div>
                    </div>
                  ))}
              </div>
            </div>
          )}

          {/* Action Buttons */}
          <div className="flex space-x-4 pt-6 border-t">
            <button
              onClick={() => onSavePlan(career.id)}
              className="bg-teal-600 text-white px-6 py-3 rounded-md font-medium hover:bg-teal-700 transition-colors"
            >
              Save to Dashboard
            </button>
            <button
              onClick={() => onFeedback(career.id, 'positive')}
              className="bg-green-100 text-green-800 px-4 py-3 rounded-md font-medium hover:bg-green-200 transition-colors"
            >
              👍 Helpful
            </button>
            <button
              onClick={() => onFeedback(career.id, 'negative')}
              className="bg-red-100 text-red-800 px-4 py-3 rounded-md font-medium hover:bg-red-200 transition-colors"
            >
              👎 Not Helpful
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

// Main App Component
function App() {
  const [currentView, setCurrentView] = useState('home');
  const [searchTerm, setSearchTerm] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [userPlans, setUserPlans] = useState([]);
  const [selectedCareer, setSelectedCareer] = useState(null);
  const [isSearching, setIsSearching] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const sessionId = getSessionId();

  // Load user plans on component mount
  useEffect(() => {
    if (currentView === 'dashboard') {
      loadUserPlans();
    }
  }, [currentView]);

  const loadUserPlans = async () => {
    try {
      const response = await axios.get(`${API}/user-plans?session_id=${sessionId}`);
      setUserPlans(response.data);
    } catch (error) {
      console.error('Error loading user plans:', error);
    }
  };

  const handleSearch = async () => {
    if (!searchTerm.trim()) return;
    
    setIsSearching(true);
    try {
      const response = await axios.get(`${API}/search?keyword=${encodeURIComponent(searchTerm)}`);
      setSearchResults(response.data);
    } catch (error) {
      console.error('Error searching careers:', error);
      setSearchResults([]);
    } finally {
      setIsSearching(false);
    }
  };

  const handleViewDetails = async (careerId) => {
    setIsLoading(true);
    try {
      const response = await axios.get(`${API}/careers/${careerId}`);
      setSelectedCareer(response.data);
    } catch (error) {
      console.error('Error fetching career details:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSavePlan = async (careerId) => {
    try {
      await axios.post(`${API}/user-plans`, {
        session_id: sessionId,
        career_id: careerId
      });
      
      // Refresh user plans if on dashboard
      if (currentView === 'dashboard') {
        await loadUserPlans();
      }
      
      alert('Career plan saved successfully!');
    } catch (error) {
      if (error.response?.status === 400) {
        alert('This career plan is already saved!');
      } else {
        console.error('Error saving plan:', error);
        alert('Error saving plan. Please try again.');
      }
    }
  };

  const handleRemovePlan = async (planId) => {
    try {
      await axios.delete(`${API}/user-plans/${planId}`);
      await loadUserPlans();
      alert('Plan removed successfully!');
    } catch (error) {
      console.error('Error removing plan:', error);
      alert('Error removing plan. Please try again.');
    }
  };

  const handleFeedback = async (careerId, rating) => {
    try {
      await axios.post(`${API}/feedback`, {
        career_id: careerId,
        session_id: sessionId,
        rating: rating
      });
      alert('Thank you for your feedback!');
    } catch (error) {
      console.error('Error submitting feedback:', error);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <Navigation currentView={currentView} setCurrentView={setCurrentView} />
      
      {currentView === 'home' && (
        <>
          <SearchSection 
            searchTerm={searchTerm}
            setSearchTerm={setSearchTerm}
            onSearch={handleSearch}
            isSearching={isSearching}
          />
          
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
            {searchResults.length > 0 ? (
              <>
                <h2 className="text-2xl font-bold text-gray-900 mb-6">
                  Search Results ({searchResults.length})
                </h2>
                <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {searchResults.map((career) => (
                    <CareerCard
                      key={career.id}
                      career={career}
                      onViewDetails={handleViewDetails}
                      onSavePlan={handleSavePlan}
                    />
                  ))}
                </div>
              </>
            ) : searchTerm && !isSearching ? (
              <div className="text-center py-12">
                <p className="text-gray-500 text-lg">No results found for "{searchTerm}"</p>
                <p className="text-gray-400">Try searching for different keywords like "developer", "analyst", or "marketing"</p>
              </div>
            ) : (
              <div className="text-center py-12">
                <p className="text-gray-500 text-lg">Search for careers above to get started</p>
                <p className="text-gray-400">Try keywords like "data analyst", "Python", or "marketing"</p>
              </div>
            )}
          </div>
        </>
      )}

      {currentView === 'dashboard' && (
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
          <h2 className="text-2xl font-bold text-gray-900 mb-6">My Saved Career Plans</h2>
          
          {userPlans.length > 0 ? (
            <div className="space-y-4">
              {userPlans.map((plan) => (
                <div key={plan.id} className="bg-white rounded-lg shadow-md border p-6">
                  <div className="flex justify-between items-start">
                    <div>
                      <h3 className="text-xl font-semibold text-gray-900 mb-2">{plan.career_title}</h3>
                      <p className="text-gray-600 text-sm">
                        Saved on {new Date(plan.saved_at).toLocaleDateString()}
                      </p>
                    </div>
                    <div className="flex space-x-2">
                      <button
                        onClick={() => handleViewDetails(plan.career_id)}
                        className="bg-blue-600 text-white px-4 py-2 rounded-md text-sm font-medium hover:bg-blue-700 transition-colors"
                      >
                        View Details
                      </button>
                      <button
                        onClick={() => handleRemovePlan(plan.id)}
                        className="bg-red-600 text-white px-4 py-2 rounded-md text-sm font-medium hover:bg-red-700 transition-colors"
                      >
                        Remove
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-12">
              <p className="text-gray-500 text-lg">No saved career plans yet</p>
              <p className="text-gray-400 mb-4">Start by searching and saving careers you're interested in</p>
              <button
                onClick={() => setCurrentView('home')}
                className="bg-blue-600 text-white px-6 py-3 rounded-md font-medium hover:bg-blue-700 transition-colors"
              >
                Explore Careers
              </button>
            </div>
          )}
        </div>
      )}

      {/* Career Details Modal */}
      {selectedCareer && (
        <CareerDetailsModal
          career={selectedCareer}
          onClose={() => setSelectedCareer(null)}
          onSavePlan={handleSavePlan}
          onFeedback={handleFeedback}
        />
      )}

      {/* Loading overlay */}
      {isLoading && (
        <div className="fixed inset-0 bg-black bg-opacity-25 flex items-center justify-center z-40">
          <div className="bg-white rounded-lg p-6">
            <p className="text-gray-600">Loading...</p>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
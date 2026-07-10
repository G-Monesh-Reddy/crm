import React, { useState, useEffect, useRef } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  fetchHcps,
  fetchInteractions,
  addInteraction,
  updateInteraction,
  deleteInteraction,
  sendChatMessage,
  selectHcp,
  setEditingId,
  addLocalMessage,
  clearDraft
} from './store';
import {
  Search,
  Calendar,
  Clock,
  Users,
  FileText,
  Plus,
  Trash2,
  Edit2,
  Mic,
  Send,
  Sparkles,
  Bot,
  User,
  CheckCircle2,
  Activity,
  Layers,
  Settings,
  Smile,
  Meh,
  Frown,
  Loader2
} from 'lucide-react';

export default function App() {
  const dispatch = useDispatch();

  // Redux Selectors
  const hcps = useSelector((state) => state.hcp.list);
  const selectedHcpId = useSelector((state) => state.hcp.selectedHcpId);
  const interactions = useSelector((state) => state.interaction.list);
  const editingId = useSelector((state) => state.interaction.editingId);
  const chatMessages = useSelector((state) => state.chat.messages);
  const chatThinking = useSelector((state) => state.chat.thinking);
  const chatDraft = useSelector((state) => state.chat.draft);

  // Local Component States
  const [chatInput, setChatInput] = useState('');
  const [sessionId] = useState(`session-${Math.random().toString(36).substr(2, 9)}`);

  // Form Fields States
  const [formHcpId, setFormHcpId] = useState('');
  const [formType, setFormType] = useState('Meeting');
  const [formDate, setFormDate] = useState(new Date().toISOString().split('T')[0]);
  const [formTime, setFormTime] = useState(new Date().toTimeString().split(' ')[0].substring(0, 5));
  const [formAttendees, setFormAttendees] = useState('');
  const [formTopics, setFormTopics] = useState('');
  const [formSentiment, setFormSentiment] = useState('Neutral');
  const [formOutcomes, setFormOutcomes] = useState('');
  const [formFollowUp, setFormFollowUp] = useState('');

  // Materials & Samples States
  const [materialsList, setMaterialsList] = useState([]);
  const [samplesList, setSamplesList] = useState([]);
  const [showMaterialsSelect, setShowMaterialsSelect] = useState(false);
  const [showSamplesSelect, setShowSamplesSelect] = useState(false);

  // Recording Simulation State
  const [isRecording, setIsRecording] = useState(false);

  const chatEndRef = useRef(null);

  // Available Seed Data for Materials & Samples
  const AVAILABLE_MATERIALS = [
    'CardioShield Brochure.pdf',
    'CardioShield Clinical Trial Phase II.pdf',
    'OncoBoost Eligibility Guidelines.pdf',
    'OncoBoost Phase III Clinical Data.pdf',
    'Medical Device Model X Specifications.pdf'
  ];

  const AVAILABLE_SAMPLES = [
    'CardioShield 5mg Starter Pack',
    'OncoBoost 10mg Trial Pack',
    'Surgical Pack Model X - Sterilized'
  ];

  // Fetch initial data
  useEffect(() => {
    dispatch(fetchHcps());
    dispatch(fetchInteractions());
  }, [dispatch]);

  // Sync selected HCP ID from store to form state
  useEffect(() => {
    if (selectedHcpId) {
      setFormHcpId(selectedHcpId.toString());
      dispatch(fetchInteractions(selectedHcpId));
    }
  }, [selectedHcpId, dispatch]);

  // Auto-scroll chat to bottom
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chatMessages, chatThinking]);

  // Populate form if in edit mode
  useEffect(() => {
    if (editingId) {
      const activeInt = interactions.find((item) => item.id === editingId);
      if (activeInt) {
        setFormHcpId(activeInt.hcp_id.toString());
        setFormType(activeInt.interaction_type);
        setFormDate(activeInt.date);
        setFormTime(activeInt.time);
        setFormAttendees(activeInt.attendees || '');
        setFormTopics(activeInt.topics_discussed || '');
        setFormSentiment(activeInt.sentiment || 'Neutral');
        setFormOutcomes(activeInt.outcomes || '');
        setFormFollowUp(activeInt.follow_up_actions || '');
        setMaterialsList(activeInt.materials_shared || []);
        setSamplesList(activeInt.samples_distributed || []);
      }
    }
  }, [editingId, interactions]);

  // Sync AI draft logged in chat into the Form UI fields
  useEffect(() => {
    if (chatDraft) {
      setFormHcpId(chatDraft.hcp_id.toString());
      setFormType(chatDraft.interaction_type);
      setFormDate(chatDraft.date);
      setFormTime(chatDraft.time);
      setFormAttendees(chatDraft.attendees || '');
      setFormTopics(chatDraft.topics_discussed || '');
      setFormSentiment(chatDraft.sentiment || 'Neutral');
      setFormOutcomes(chatDraft.outcomes || '');
      setFormFollowUp(chatDraft.follow_up_actions || '');
      setMaterialsList(chatDraft.materials_shared || []);
      setSamplesList(chatDraft.samples_distributed || []);
      
      // Select the HCP in global context as well
      dispatch(selectHcp(chatDraft.hcp_id));

      // Show a toast or notification in chat
      dispatch(addLocalMessage({
        id: `sys-${Date.now()}`,
        sender: 'system',
        text: `✨ Form updated automatically based on AI tool execution for "${chatDraft.hcp_name}"!`,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      }));

      dispatch(clearDraft());
    }
  }, [chatDraft, dispatch]);

  const handleHcpChange = (e) => {
    const id = parseInt(e.target.value, 10);
    setFormHcpId(e.target.value);
    dispatch(selectHcp(id));
    dispatch(fetchInteractions(id));
  };

  // Materials Shared Actions
  const addMaterial = (name) => {
    if (!materialsList.some(item => item.name === name)) {
      setMaterialsList([...materialsList, { name }]);
    }
    setShowMaterialsSelect(false);
  };

  const removeMaterial = (name) => {
    setMaterialsList(materialsList.filter(item => item.name !== name));
  };

  // Samples Actions
  const addSample = (name) => {
    if (!samplesList.some(item => item.name === name)) {
      setSamplesList([...samplesList, { name }]);
    }
    setShowSamplesSelect(false);
  };

  const removeSample = (name) => {
    setSamplesList(samplesList.filter(item => item.name !== name));
  };

  // Simulating Voice Recording Summary
  const simulateVoiceRecording = () => {
    setIsRecording(true);
    setTimeout(() => {
      setIsRecording(false);
      setFormTopics("Met Dr. Jane Smith at Mayo Clinic. Conducted a review of the clinical trial data for CardioShield 5mg. Discussed safety endpoints and efficacy statistics. She displayed a highly positive response.");
      setFormSentiment("Positive");
      setFormAttendees("Dr. Jane Smith, Clinical Director");
      setFormOutcomes("Dr. Smith expressed interest and scheduled a follow-up trial review. She requested patient enrollment cards.");
      setFormFollowUp("Deliver patient enrollment starter kits and clinical PDF files by Friday.");
      
      // Auto-add materials and samples that align with recording
      setMaterialsList([{ name: "CardioShield Clinical Trial Phase II.pdf" }]);
      setSamplesList([{ name: "CardioShield 5mg Starter Pack" }]);
    }, 2500);
  };

  // Form Submit (Standard form route)
  const handleSubmit = (e) => {
    e.preventDefault();
    if (!formHcpId) {
      alert("Please select a Healthcare Professional.");
      return;
    }

    const payload = {
      hcp_id: parseInt(formHcpId, 10),
      interaction_type: formType,
      date: formDate,
      time: formTime,
      attendees: formAttendees,
      topics_discussed: formTopics,
      materials_shared: materialsList,
      samples_distributed: samplesList,
      sentiment: formSentiment,
      outcomes: formOutcomes,
      follow_up_actions: formFollowUp,
      ai_suggestions: [
        "Schedule follow-up meeting in 2 weeks",
        "Send clinical summary data PDF"
      ]
    };

    if (editingId) {
      dispatch(updateInteraction({ id: editingId, data: payload })).then(() => {
        resetForm();
      });
    } else {
      dispatch(addInteraction(payload)).then(() => {
        resetForm();
      });
    }
  };

  const resetForm = () => {
    dispatch(setEditingId(null));
    setFormType('Meeting');
    setFormDate(new Date().toISOString().split('T')[0]);
    setFormTime(new Date().toTimeString().split(' ')[0].substring(0, 5));
    setFormAttendees('');
    setFormTopics('');
    setFormSentiment('Neutral');
    setFormOutcomes('');
    setFormFollowUp('');
    setMaterialsList([]);
    setSamplesList([]);
  };

  // Send AI Chat Message
  const handleSendChat = (e) => {
    e.preventDefault();
    if (!chatInput.trim()) return;

    const userMsg = chatInput;
    setChatInput('');

    // Add message locally first
    dispatch(addLocalMessage({
      id: Date.now().toString(),
      sender: 'user',
      text: userMsg,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    }));

    // Trigger LangGraph Agent backend endpoint
    dispatch(sendChatMessage({ message: userMsg, sessionId }));
  };

  // Click suggestions to populate follow-up Actions
  const applySuggestion = (text) => {
    if (formFollowUp) {
      setFormFollowUp(formFollowUp + "\n- " + text);
    } else {
      setFormFollowUp("- " + text);
    }
  };

  return (
    <div className="crm-app">
      {/* HEADER NAVBAR */}
      <header className="navbar">
        <div className="brand">
          <Activity className="brand-icon" />
          <span className="brand-title">LuminaCRM</span>
          <span className="badge">HCP Portal</span>
        </div>
        <div className="header-actions">
          <div className="active-hcp-selector">
            <span className="selector-label">Focus HCP:</span>
            <select value={formHcpId} onChange={handleHcpChange} className="hcp-dropdown">
              <option value="">Select an HCP...</option>
              {hcps.map((h) => (
                <option key={h.id} value={h.id}>
                  {h.name} ({h.specialty} - {h.hospital})
                </option>
              ))}
            </select>
          </div>
          <button className="btn-icon">
            <Settings size={18} />
          </button>
        </div>
      </header>

      {/* DASHBOARD GRID */}
      <main className="dashboard-grid">
        {/* LEFT COLUMN: STRUCTURED FORM */}
        <section className="card form-panel">
          <div className="card-header">
            <h2 className="card-title">
              <Layers size={18} className="icon-gradient" />
              {editingId ? `Edit Interaction (#${editingId})` : 'Interaction Details'}
            </h2>
            {editingId && (
              <button onClick={resetForm} className="btn-secondary btn-sm">
                Cancel Edit
              </button>
            )}
          </div>
          
          <form onSubmit={handleSubmit} className="structured-form">
            <div className="form-row">
              <div className="form-group flex-2">
                <label>HCP Name</label>
                <div className="select-wrapper">
                  <select value={formHcpId} onChange={handleHcpChange} required className="form-input">
                    <option value="">Select or search HCP...</option>
                    {hcps.map((h) => (
                      <option key={h.id} value={h.id}>
                        {h.name} - {h.specialty} ({h.hospital})
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="form-group flex-1">
                <label>Interaction Type</label>
                <select
                  value={formType}
                  onChange={(e) => setFormType(e.target.value)}
                  className="form-input"
                >
                  <option value="Meeting">Meeting</option>
                  <option value="Call">Call</option>
                  <option value="Email">Email</option>
                  <option value="Webinar">Webinar</option>
                </select>
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>Date</label>
                <div className="input-icon-wrapper">
                  <Calendar size={16} className="input-icon" />
                  <input
                    type="date"
                    value={formDate}
                    onChange={(e) => setFormDate(e.target.value)}
                    required
                    className="form-input icon-indent"
                  />
                </div>
              </div>

              <div className="form-group">
                <label>Time</label>
                <div className="input-icon-wrapper">
                  <Clock size={16} className="input-icon" />
                  <input
                    type="time"
                    value={formTime}
                    onChange={(e) => setFormTime(e.target.value)}
                    required
                    className="form-input icon-indent"
                  />
                </div>
              </div>
            </div>

            <div className="form-group">
              <label>Attendees</label>
              <div className="input-icon-wrapper">
                <Users size={16} className="input-icon" />
                <input
                  type="text"
                  value={formAttendees}
                  onChange={(e) => setFormAttendees(e.target.value)}
                  placeholder="Enter names or search..."
                  className="form-input icon-indent"
                />
              </div>
            </div>

            <div className="form-group">
              <label>Topics Discussed</label>
              <textarea
                value={formTopics}
                onChange={(e) => setFormTopics(e.target.value)}
                placeholder="Enter key discussion points..."
                className="form-input textarea"
                rows={3}
                required
              />
            </div>

            <button
              type="button"
              onClick={simulateVoiceRecording}
              className={`btn-voice-note ${isRecording ? 'recording' : ''}`}
            >
              <Mic size={16} className={isRecording ? 'pulse' : ''} />
              {isRecording ? 'Listening and generating summary...' : '✨ Summarize from Voice Note (Requires Consent)'}
            </button>

            {/* MATERIALS AND SAMPLES GRID */}
            <div className="materials-samples-section">
              <div className="sub-panel">
                <div className="sub-panel-header">
                  <span>Materials Shared</span>
                  <div className="dropdown-container">
                    <button
                      type="button"
                      onClick={() => setShowMaterialsSelect(!showMaterialsSelect)}
                      className="btn-text-action"
                    >
                      <Search size={14} /> Search/Add
                    </button>
                    {showMaterialsSelect && (
                      <div className="dropdown-menu">
                        {AVAILABLE_MATERIALS.map((m) => (
                          <div key={m} onClick={() => addMaterial(m)} className="dropdown-item">
                            {m}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
                <div className="pill-container">
                  {materialsList.length === 0 ? (
                    <span className="empty-text">No materials added.</span>
                  ) : (
                    materialsList.map((m) => (
                      <span key={m.name} className="pill">
                        {m.name}
                        <button type="button" onClick={() => removeMaterial(m.name)} className="btn-pill-remove">×</button>
                      </span>
                    ))
                  )}
                </div>
              </div>

              <div className="sub-panel">
                <div className="sub-panel-header">
                  <span>Samples Distributed</span>
                  <div className="dropdown-container">
                    <button
                      type="button"
                      onClick={() => setShowSamplesSelect(!showSamplesSelect)}
                      className="btn-text-action"
                    >
                      <Plus size={14} /> Add Sample
                    </button>
                    {showSamplesSelect && (
                      <div className="dropdown-menu">
                        {AVAILABLE_SAMPLES.map((s) => (
                          <div key={s} onClick={() => addSample(s)} className="dropdown-item">
                            {s}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
                <div className="pill-container">
                  {samplesList.length === 0 ? (
                    <span className="empty-text">No samples added.</span>
                  ) : (
                    samplesList.map((s) => (
                      <span key={s.name} className="pill pill-success">
                        {s.name}
                        <button type="button" onClick={() => removeSample(s.name)} className="btn-pill-remove">×</button>
                      </span>
                    ))
                  )}
                </div>
              </div>
            </div>

            {/* SENTIMENT */}
            <div className="form-group">
              <label>Observed/Inferred HCP Sentiment</label>
              <div className="sentiment-radio-group">
                <label className={`sentiment-btn Positive ${formSentiment === 'Positive' ? 'active' : ''}`}>
                  <input
                    type="radio"
                    name="sentiment"
                    value="Positive"
                    checked={formSentiment === 'Positive'}
                    onChange={() => setFormSentiment('Positive')}
                  />
                  <Smile size={16} /> Positive
                </label>

                <label className={`sentiment-btn Neutral ${formSentiment === 'Neutral' ? 'active' : ''}`}>
                  <input
                    type="radio"
                    name="sentiment"
                    value="Neutral"
                    checked={formSentiment === 'Neutral'}
                    onChange={() => setFormSentiment('Neutral')}
                  />
                  <Meh size={16} /> Neutral
                </label>

                <label className={`sentiment-btn Negative ${formSentiment === 'Negative' ? 'active' : ''}`}>
                  <input
                    type="radio"
                    name="sentiment"
                    value="Negative"
                    checked={formSentiment === 'Negative'}
                    onChange={() => setFormSentiment('Negative')}
                  />
                  <Frown size={16} /> Negative
                </label>
              </div>
            </div>

            <div className="form-group">
              <label>Outcomes</label>
              <textarea
                value={formOutcomes}
                onChange={(e) => setFormOutcomes(e.target.value)}
                placeholder="Key outcomes or agreements..."
                className="form-input textarea"
                rows={2}
              />
            </div>

            <div className="form-group">
              <label>Follow-up Actions</label>
              <textarea
                value={formFollowUp}
                onChange={(e) => setFormFollowUp(e.target.value)}
                placeholder="Enter next steps or tasks..."
                className="form-input textarea"
                rows={2}
              />
            </div>

            {/* AI SUGGESTED FOLLOWUPS */}
            <div className="ai-suggestions-container">
              <span className="ai-suggestions-title">AI Suggested Follow-ups:</span>
              <div className="suggestions-list">
                <button
                  type="button"
                  onClick={() => applySuggestion("Schedule follow-up meeting in 2 weeks")}
                  className="suggestion-link"
                >
                  + Schedule follow-up meeting in 2 weeks
                </button>
                <button
                  type="button"
                  onClick={() => applySuggestion("Send OncoBoost Phase III PDF")}
                  className="suggestion-link"
                >
                  + Send OncoBoost Phase III PDF
                </button>
                <button
                  type="button"
                  onClick={() => applySuggestion("Add Dr. Sharma to advisory board invite list")}
                  className="suggestion-link"
                >
                  + Add Dr. Sharma to advisory board invite list
                </button>
              </div>
            </div>

            <button type="submit" className="btn-primary btn-submit">
              {editingId ? 'Update Interaction Record' : 'Save Interaction Details'}
            </button>
          </form>
        </section>

        {/* RIGHT COLUMN: AI CHAT ASSISTANT */}
        <section className="card chat-panel">
          <div className="card-header">
            <h2 className="card-title">
              <Sparkles size={18} className="icon-gradient animate-pulse" />
              AI Assistant
            </h2>
            <span className="sub-title">Log interaction via chat</span>
          </div>

          <div className="chat-viewport">
            {chatMessages.map((msg) => (
              <div key={msg.id} className={`chat-message ${msg.sender}`}>
                <div className="message-avatar">
                  {msg.sender === 'agent' ? <Bot size={16} /> : msg.sender === 'system' ? <Activity size={14} /> : <User size={16} />}
                </div>
                <div className="message-bubble-wrapper">
                  <div className="message-bubble">
                    <p className="message-text">{msg.text}</p>
                    
                    {/* Tool Calls Logs inside Chat Messages */}
                    {msg.toolCalls && msg.toolCalls.length > 0 && (
                      <div className="tool-execution-logs">
                        {msg.toolCalls.map((tc, idx) => (
                          <div key={idx} className="tool-log-item">
                            <span className="tool-badge">🛠️ Tool Executed</span>
                            <code className="tool-code">
                              {tc.name}({JSON.stringify(tc.args)})
                            </code>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                  <span className="message-time">{msg.timestamp}</span>
                </div>
              </div>
            ))}

            {chatThinking && (
              <div className="chat-message agent">
                <div className="message-avatar">
                  <Bot size={16} />
                </div>
                <div className="message-bubble-wrapper">
                  <div className="message-bubble thinking-bubble">
                    <Loader2 size={16} className="animate-spin text-indigo-400" />
                    <span>Agent is evaluating conversation and triggering sales tools...</span>
                  </div>
                </div>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          <form onSubmit={handleSendChat} className="chat-input-bar">
            <input
              type="text"
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
              placeholder="Describe interaction conversationally..."
              className="chat-input"
              disabled={chatThinking}
            />
            <button type="submit" className="btn-chat-send" disabled={chatThinking || !chatInput.trim()}>
              <Send size={16} />
              <span>Log</span>
            </button>
          </form>
        </section>
      </main>

      {/* BOTTOM SECTION: TIMELINE HISTORICAL LIST */}
      <section className="card timeline-section">
        <div className="card-header">
          <h2 className="card-title">
            <FileText size={18} className="icon-gradient" />
            Interaction History Feed
          </h2>
          <span className="text-secondary-sm">Showing historical interactions for focused HCP</span>
        </div>

        <div className="timeline-list">
          {interactions.length === 0 ? (
            <div className="empty-state">
              <Activity size={32} className="text-muted animate-pulse" />
              <p>No historical interactions found. Choose another HCP or log a new interaction above.</p>
            </div>
          ) : (
            interactions.map((item) => {
              const hcpObj = hcps.find(h => h.id === item.hcp_id);
              return (
                <div key={item.id} className={`timeline-card sentiment-${item.sentiment}`}>
                  <div className="timeline-card-header">
                    <div className="timeline-meta">
                      <span className={`type-badge type-${item.interaction_type.toLowerCase()}`}>
                        {item.interaction_type}
                      </span>
                      <span className="meta-item">
                        <Calendar size={14} /> {item.date}
                      </span>
                      <span className="meta-item">
                        <Clock size={14} /> {item.time}
                      </span>
                      <span className="meta-item">
                        <User size={14} /> {hcpObj ? hcpObj.name : 'Unknown HCP'}
                      </span>
                    </div>

                    <div className="timeline-actions">
                      <button
                        onClick={() => dispatch(setEditingId(item.id))}
                        className="btn-icon-sm edit"
                        title="Edit Interaction Record"
                      >
                        <Edit2 size={14} />
                      </button>
                      <button
                        onClick={() => {
                          if (confirm("Are you sure you want to delete this interaction record?")) {
                            dispatch(deleteInteraction(item.id));
                          }
                        }}
                        className="btn-icon-sm delete"
                        title="Delete Interaction Record"
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </div>

                  <div className="timeline-card-body">
                    <div className="body-block">
                      <strong>Topics & Discussions:</strong>
                      <p>{item.topics_discussed}</p>
                    </div>

                    {item.attendees && (
                      <div className="body-block">
                        <strong>Attendees:</strong>
                        <span> {item.attendees}</span>
                      </div>
                    )}

                    {/* Shared Items */}
                    <div className="shared-grid">
                      {item.materials_shared && item.materials_shared.length > 0 && (
                        <div className="shared-sub-block">
                          <strong>Materials Shared:</strong>
                          <div className="timeline-pill-list">
                            {item.materials_shared.map((m, idx) => (
                              <span key={idx} className="timeline-pill">{m.name}</span>
                            ))}
                          </div>
                        </div>
                      )}

                      {item.samples_distributed && item.samples_distributed.length > 0 && (
                        <div className="shared-sub-block">
                          <strong>Samples Distributed:</strong>
                          <div className="timeline-pill-list">
                            {item.samples_distributed.map((s, idx) => (
                              <span key={idx} className="timeline-pill timeline-pill-success">{s.name}</span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>

                    <div className="timeline-outcomes-grid">
                      {item.outcomes && (
                        <div className="outcomes-block">
                          <strong>Outcomes:</strong>
                          <p>{item.outcomes}</p>
                        </div>
                      )}

                      {item.follow_up_actions && (
                        <div className="outcomes-block">
                          <strong>Follow-up Action Plan:</strong>
                          <p>{item.follow_up_actions}</p>
                        </div>
                      )}
                    </div>

                    {item.ai_suggestions && item.ai_suggestions.length > 0 && (
                      <div className="ai-recommendations-block">
                        <strong>🤖 AI Suggestions:</strong>
                        <ul className="timeline-bullets">
                          {item.ai_suggestions.map((suggestion, idx) => (
                            <li key={idx}>{suggestion}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                </div>
              );
            })
          )}
        </div>
      </section>
    </div>
  );
}

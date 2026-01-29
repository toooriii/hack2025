import React, { useState, useEffect } from 'react';
import {
    User,
    Calendar,
    CreditCard,
    DollarSign,
    Briefcase,
    FileText,
    RefreshCw,
    Brain,
    Database,
    TrendingUp
} from 'lucide-react';
import { apiService } from '../services/api';

interface PredictionResult {
    predicted_income: number;
    confidence: number;
    model_version: string;
}

interface ClientData {
    id: number;
    age: number;
    gender: string;
    income?: number;
    salary_6to12m_avg?: number;
}
import './UserCard.css';

export interface UserCardProps {
    user: {
        name: string;
        position: string;
        department: string;
        email: string;
        phone?: string;
        fillPercentage: number;
        creditScore: number;
        monthlyIncome: string;
        requestedAmount: string;
        employmentYears: string;
        existingLoans: string;
    };
    clientId?: string;
    onFillPercentageChange?: (percentage: number) => void;
}

export const UserCard: React.FC<UserCardProps> = ({ user, clientId, onFillPercentageChange }) => {
    const [clientData, setClientData] = useState<ClientData | null>(null);
    const [prediction, setPrediction] = useState<PredictionResult | null>(null);
    const [mlStatus, setMlStatus] = useState<any>(null);
    const [loading, setLoading] = useState(false);
    const [actionLoading, setActionLoading] = useState<string>('');

    useEffect(() => {
        if (clientId) {
            loadClientData();
        }
        checkMLStatus();
    }, [clientId]);

    const loadClientData = async () => {
        if (!clientId) return;
        try {
            setActionLoading('loading-client');
            const data = await apiService.getClient(clientId);
            setClientData(data);
        } catch (error) {
            console.error('Ошибка загрузки данных клиента:', error);
        } finally {
            setActionLoading('');
        }
    };

    const checkMLStatus = async () => {
        try {
            const status = await apiService.getMLStatus();
            setMlStatus(status);
        } catch (error) {
            console.error('Ошибка проверки статуса ML:', error);
        }
    };

    const handleLoadData = async () => {
        try {
            setActionLoading('load-data');
            const result = await apiService.loadMLData();
            alert(result.message);
            await checkMLStatus();
        } catch (error) {
            console.error('Ошибка загрузки данных:', error);
            alert('Ошибка загрузки данных');
        } finally {
            setActionLoading('');
        }
    };

    const handleTrainModel = async () => {
        try {
            setActionLoading('train-model');
            const result = await apiService.trainModel();
            alert(result.message);
            await checkMLStatus();
        } catch (error) {
            console.error('Ошибка обучения модели:', error);
            alert('Ошибка обучения модели');
        } finally {
            setActionLoading('');
        }
    };

    const handlePredictIncome = async () => {
        if (!clientId) return;
        try {
            setActionLoading('predict-income');
            const result = await apiService.predictIncome(clientId);
            setPrediction(result);

            const newFillPercentage = Math.min(100, Math.max(0,
                Math.round((result.predicted_income / 100000) * 100)
            ));

            if (onFillPercentageChange) {
                onFillPercentageChange(newFillPercentage);
            }
        } catch (error) {
            console.error('Ошибка предсказания:', error);
            alert('Ошибка предсказания дохода');
        } finally {
            setActionLoading('');
        }
    };

    const handleApprove = () => {
        if (prediction) {
            alert(`✅ Заявка одобрена!\nПрогнозируемый доход: ${prediction.predicted_income.toLocaleString()} ₽\nУверенность: ${(prediction.confidence * 100).toFixed(1)}%`);
        } else {
            alert('⚠️ Сначала выполните предсказание дохода');
        }
    };

    const handleDecline = () => {
        alert('❌ Заявка отклонена');
    };

    const handleRequestInfo = () => {
        alert('📧 Запрос информации отправлен клиенту');
    };

    const isLoading = (action: string) => actionLoading === action;

    return (
        <div className="user-card">
            <div className="card-header">
                <h2>Клиент</h2>
                {mlStatus && (
                    <span className={`ml-status ${mlStatus.is_trained ? 'status-ready' : 'status-not-ready'}`}>
                        {mlStatus.is_trained ? '✅ ML Готов' : '⚠️ ML Не обучен'}
                    </span>
                )}
            </div>

            <div className="customer-info">
                <div className="info-row">
                    <User className="info-icon" />
                    <span className="label">ФИО</span>
                    <span className="value">
            {clientData?.name || user.name}
        </span>
                </div>

                <div className="divider"></div>

                <div className="info-row">
                    <span className="label">ID клиента:</span>
                    <span className="value">{clientId || user.department}</span>
                    <span className="badge">{user.position}</span>
                </div>
            </div>

            <div className="divider"></div>

            <div className="ml-controls">
                <h4>ML Система прогнозирования</h4>
                <div className="control-buttons">
                    <button
                        onClick={handleLoadData}
                        disabled={!!actionLoading}
                        className={`btn btn-secondary ${isLoading('load-data') ? 'loading' : ''}`}
                    >
                        <Database size={16} />
                        {isLoading('load-data') ? 'Загрузка...' : 'Загрузить данные'}
                    </button>
                    <button
                        onClick={handleTrainModel}
                        disabled={!!actionLoading}
                        className={`btn btn-secondary ${isLoading('train-model') ? 'loading' : ''}`}
                    >
                        <Brain size={16} />
                        {isLoading('train-model') ? 'Обучение...' : 'Обучить модель'}
                    </button>
                    <button
                        onClick={handlePredictIncome}
                        disabled={!!actionLoading || !mlStatus?.is_trained}
                        className={`btn btn-primary ${isLoading('predict-income') ? 'loading' : ''}`}
                    >
                        <TrendingUp size={16} />
                        {isLoading('predict-income') ? 'Прогноз...' : 'Предсказать доход'}
                    </button>
                </div>
            </div>

            <div className="divider"></div>

            <div className="detail-list">
                {clientData && (
                    <>
                        <div className="detail-item">
                            <User className="detail-icon" />
                            <span className="label">Возраст</span>
                            <span className="value">{clientData.age} лет</span>
                        </div>
                        <div className="detail-item">
                            <User className="detail-icon" />
                            <span className="label">Пол</span>
                            <span className="value">{clientData.gender === 'M' ? 'Мужской' : 'Женский'}</span>
                        </div>
                        <div className="detail-item">
                            <DollarSign className="detail-icon" />
                            <span className="label">Текущий доход</span>
                            <span className="value">{clientData.income?.toLocaleString()} ₽</span>
                        </div>
                        <div className="detail-item">
                            <DollarSign className="detail-icon" />
                            <span className="label">Средняя зарплата (6-12 мес)</span>
                            <span className="value">{clientData.salary_6to12m_avg?.toLocaleString()} ₽</span>
                        </div>
                    </>
                )}

                <div className="detail-item">
                    <CreditCard className="detail-icon" />
                    <span className="label">Кредитный рейтинг</span>
                    <span className="value score-high">{user.creditScore}</span>
                </div>
                <div className="detail-item">
                    <FileText className="detail-icon" />
                    <span className="label">Запрашиваемая сумма</span>
                    <span className="value">{user.requestedAmount}</span>
                </div>
                <div className="detail-item">
                    <Briefcase className="detail-icon" />
                    <span className="label">Опыт работы</span>
                    <span className="value">{user.employmentYears}</span>
                </div>
                <div className="detail-item">
                    <RefreshCw className="detail-icon" />
                    <span className="label">Текущие займы</span>
                    <span className="value">{user.existingLoans}</span>
                </div>

                {prediction && (
                    <>
                        <div className="divider"></div>
                        <div className="prediction-section">
                            <h4>Результат ML прогноза</h4>
                            <div className="detail-item prediction-result">
                                <TrendingUp className="detail-icon" />
                                <span className="label">Прогнозируемый доход</span>
                                <span className="value highlight">
                                    {prediction.predicted_income.toLocaleString()} ₽
                                </span>
                            </div>
                            <div className="detail-item">
                                <span className="label">Уверенность модели</span>
                                <span className="value confidence">
                                    {(prediction.confidence * 100).toFixed(1)}%
                                </span>
                            </div>
                            <div className="detail-item">
                                <span className="label">Версия модели</span>
                                <span className="value model-version">{prediction.model_version}</span>
                            </div>
                        </div>
                    </>
                )}
            </div>

            <div className="action-section">
                <button
                    onClick={handleApprove}
                    className="process-btn"
                    disabled={!prediction}
                >
                    {prediction ? 'Одобрить заявку' : '⚠️ Сначала выполните предсказание'}
                </button>
                <div className="action-buttons">
                    <button
                        onClick={handleRequestInfo}
                        className="request-btn"
                    >
                        Запросить информацию
                    </button>
                    <button
                        onClick={handleDecline}
                        className="decline-btn"
                    >
                        Отказать
                    </button>
                </div>
            </div>

            {actionLoading && (
                <div className="loading-overlay">
                    <div className="spinner"></div>
                    <span>
                        {actionLoading === 'load-data' && 'Загрузка данных в БД...'}
                        {actionLoading === 'train-model' && 'Обучение ML модели...'}
                        {actionLoading === 'predict-income' && 'Прогнозирование дохода...'}
                        {actionLoading === 'loading-client' && 'Загрузка данных клиента...'}
                    </span>
                </div>
            )}
        </div>
    );
};
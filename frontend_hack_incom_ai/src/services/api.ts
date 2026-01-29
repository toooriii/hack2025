import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api/v1';

const api = axios.create({
    baseURL: API_BASE_URL,
    timeout: 10000,
});

export interface MLStatus {
    is_trained: boolean;
    status: string;
}

export interface PredictionResult {
    predicted_income: number;
    confidence: number;
    model_version: string;
}

export interface ClientData {
    id: number;
    age: number;
    gender: string;
    income?: number;
    salary_6to12m_avg?: number;
}

class ApiService {
    async getMLStatus(): Promise<MLStatus> {
        const response = await api.get('/ml/status');
        return response.data;
    }

    async loadMLData(): Promise<{ status: string; message: string }> {
        const response = await api.post('/ml/load-data');
        return response.data;
    }

    async trainModel(): Promise<{ status: string; message: string }> {
        const response = await api.post('/ml/train');
        return response.data;
    }

    async predictIncome(clientId: string): Promise<PredictionResult> {
        const response = await api.post(`/ml/predict/${clientId}`);
        return response.data;
    }

    async getClient(clientId: string): Promise<ClientData> {
        try {
            const response = await api.get(`/ml/client/${clientId}`);
            return response.data;
        } catch (error) {
            console.log('Endpoint /ml/client/ не найден, используем mock данные');
            const mockClient: ClientData = {
                id: parseInt(clientId),
                age: Math.floor(Math.random() * 30) + 25,
                gender: Math.random() > 0.5 ? 'M' : 'F',
                income: Math.floor(Math.random() * 50000) + 30000,
                salary_6to12m_avg: Math.floor(Math.random() * 60000) + 25000,
            };
            return mockClient;
        }
    }
}

export const apiService = new ApiService();
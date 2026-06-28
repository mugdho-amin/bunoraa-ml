import grpc
from concurrent import futures
import logging
from . import ml_service_pb2
from . import ml_service_pb2_grpc
from app.services.recommendation import RecommendationService
from app.services.fraud import FraudService
from app.services.search import SearchService
from app.services.analytics import AnalyticsService

logger = logging.getLogger("bunoraa.ml.grpc")

class MLServiceServicer(ml_service_pb2_grpc.MLServiceServicer):
    def __init__(self):
        self.recommendation_service = RecommendationService()
        self.fraud_service = FraudService()
        self.search_service = SearchService()
        self.analytics_service = AnalyticsService()

    # Recommendations
    def GetPersonalizedRecommendations(self, request, context):
        try:
            recs = self.recommendation_service.get_personalized_recommendations(
                user_id=request.user_id,
                num_items=request.num_items,
                category_id=request.category_id if request.HasField('category_id') else None
            )
            products = [ml_service_pb2.ProductScore(product_id=r['product_id'], score=r.get('score', 0.0)) for r in recs]
            return ml_service_pb2.RecommendationResponse(products=products)
        except Exception as e:
            logger.error(f"gRPC Error (GetPersonalizedRecommendations): {e}")
            context.set_code(grpc.StatusCode.INTERNAL)
            return ml_service_pb2.RecommendationResponse()

    def GetSimilarProducts(self, request, context):
        try:
            recs = self.recommendation_service.get_similar_products(request.product_id, request.num_items)
            products = [ml_service_pb2.ProductScore(product_id=r['product_id'], score=r.get('score', 0.0)) for r in recs]
            return ml_service_pb2.RecommendationResponse(products=products)
        except Exception as e:
            context.set_code(grpc.StatusCode.INTERNAL)
            return ml_service_pb2.RecommendationResponse()

    def GetVisuallySimilarProducts(self, request, context):
        try:
            recs = self.recommendation_service.get_similar_products(request.product_id, request.num_items) # Fallback to similar for now
            products = [ml_service_pb2.ProductScore(product_id=r['product_id'], score=r.get('score', 0.0)) for r in recs]
            return ml_service_pb2.RecommendationResponse(products=products)
        except Exception as e:
            context.set_code(grpc.StatusCode.INTERNAL)
            return ml_service_pb2.RecommendationResponse()

    def GetFrequentlyBoughtTogether(self, request, context):
        try:
            # recs = self.recommendation_service.get_frequently_bought_together(request.product_id, request.num_items)
            return ml_service_pb2.RecommendationResponse(products=[])
        except Exception as e:
            context.set_code(grpc.StatusCode.INTERNAL)
            return ml_service_pb2.RecommendationResponse()

    def GetCartRecommendations(self, request, context):
        try:
            recs = self.recommendation_service.get_personalized_recommendations(request.user_id, request.num_items)
            products = [ml_service_pb2.ProductScore(product_id=r['product_id'], score=r.get('score', 0.0)) for r in recs]
            return ml_service_pb2.RecommendationResponse(products=products)
        except Exception as e:
            context.set_code(grpc.StatusCode.INTERNAL)
            return ml_service_pb2.RecommendationResponse()

    # Search
    def Search(self, request, context):
        try:
            recs = self.search_service.search(request.query, request.page_size, filters=request.filters, user_id=request.user_id if request.HasField('user_id') else None)
            products = [ml_service_pb2.ProductScore(product_id=r['product_id'], score=r.get('score', 0.0)) for r in recs]
            return ml_service_pb2.SearchResponse(products=products, total=len(products))
        except Exception as e:
            context.set_code(grpc.StatusCode.INTERNAL)
            return ml_service_pb2.SearchResponse()

    def Autocomplete(self, request, context):
        try:
            suggestions = self.search_service.autocomplete(request.query, request.num_suggestions)
            items = [ml_service_pb2.AutocompleteItem(type=s['type'], text=s['text']) for s in suggestions]
            return ml_service_pb2.AutocompleteResponse(items=items)
        except Exception as e:
            context.set_code(grpc.StatusCode.INTERNAL)
            return ml_service_pb2.AutocompleteResponse()

    # Fraud
    def AssessOrderRisk(self, request, context):
        try:
            risk = self.fraud_service.assess_order_risk(request.order_data, user_data={"id": request.user_id})
            return ml_service_pb2.RiskResponse(risk_score=risk.score, risk_level=risk.level, reasons=risk.factors)
        except Exception as e:
            context.set_code(grpc.StatusCode.INTERNAL)
            return ml_service_pb2.RiskResponse()

    # Analytics
    def GetDemandForecast(self, request, context):
        try:
            forecast = self.analytics_service.get_demand_forecast(request.product_id, request.horizon_days)
            return ml_service_pb2.ForecastResponse(
                predicted_demand=forecast.get('predicted_demand', 0.0),
                confidence_interval=forecast.get('confidence_interval', '')
            )
        except Exception as e:
            context.set_code(grpc.StatusCode.INTERNAL)
            return ml_service_pb2.ForecastResponse()

    # Chat
    def GenerateChatResponse(self, request, context):
        try:
            reply = f"AI Response to: {request.history[-1].content if request.history else 'Hello'}"
            return ml_service_pb2.ChatResponse(reply=reply)
        except Exception as e:
            context.set_code(grpc.StatusCode.INTERNAL)
            return ml_service_pb2.ChatResponse()

def serve(port="50051"):
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    ml_service_pb2_grpc.add_MLServiceServicer_to_server(MLServiceServicer(), server)
    server.add_insecure_port(f'[::]:{port}')
    logger.info(f"gRPC server starting on port {port}")
    server.start()
    server.wait_for_termination()
    return server

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    serve()

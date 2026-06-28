import grpc
import sys
import os

# Add the grpc_server path to sys.path so we can import the generated protos
sys.path.append(os.path.join(os.path.dirname(__file__), 'app', 'grpc_server'))

import ml_service_pb2
import ml_service_pb2_grpc

def test_ml_service():
    # In docker-compose, this would be 'ml_service:50051'
    # For local testing, use 'localhost:50051'
    channel = grpc.insecure_channel('localhost:50051')
    stub = ml_service_pb2_grpc.MLServiceStub(channel)

    print("Testing ML Service gRPC connection...")
    
    try:
        # Test Recommendations
        print("\n1. Testing Recommendations...")
        req = ml_service_pb2.RecommendationRequest(user_id=1, num_items=5)
        resp = stub.GetPersonalizedRecommendations(req, timeout=5)
        print(f"Response: Found {len(resp.products)} products")
        for p in resp.products:
            print(f" - Product ID: {p.product_id}, Score: {p.score:.2f}")

        # Test Chat
        print("\n2. Testing Chat...")
        chat_req = ml_service_pb2.ChatRequest(
            system_prompt="You are a helpful assistant.",
            history=[ml_service_pb2.ChatMessage(role="user", content="Hello!")],
            personalization={"customer_name": "Test User"}
        )
        chat_resp = stub.GenerateChatResponse(chat_req, timeout=5)
        print(f"AI Reply: {chat_resp.reply}")

        print("\n✅ ML Service is FUNCTIONAL and communicating via gRPC.")
        
    except grpc.RpcError as e:
        print(f"\n❌ gRPC Connection Failed: {e}")
        print("Note: Make sure the ML service is running (e.g., via docker-compose or uvicorn)")

if __name__ == "__main__":
    test_ml_service()

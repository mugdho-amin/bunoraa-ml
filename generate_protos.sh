python -m grpc_tools.protoc -I./protos --python_out=./app/grpc_server --grpc_python_out=./app/grpc_server ./protos/ml_service.proto

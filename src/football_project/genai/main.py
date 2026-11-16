from football_project.genai.football_analyst import FootballAnalyst
from football_project.ml.contracts.contracts import MatchRequest, MatchPrediction
from football_project.repositories.factory import create_repository
from football_project.ml.predictors.match_predictor import MatchPredictor

if __name__ == "__main__":
    football_analyst = FootballAnalyst()
    predictor = MatchPredictor(
        model_path="models/model.joblib",
        manifest_path="models/manifest.json"
    )
    manifest = predictor.manifest
    match = create_repository().get_random_match()
    match_request = MatchRequest(**match[manifest["feature_columns"]].to_dict())
    # response = football_analyst.analyze_match(match_data=match_request, prediction=predictor.predict(match))
    # print("Match Data:", match_request)
    # print("Prediction:", predictor.predict(match))
    # print("Analysis:", response)
    
    
    # match_prediction = predictor.predict(match)
    # analysis = football_analyst.analyze_match_bets(prediction=match_prediction)
    # print("Match Data:", match_request)
    # print("Prediction:", match_prediction)
    # print("Betting Analysis:", analysis) 
    mensaje = input("Ingrese el mensaje para el analista de fútbol: ")
    match_prediction = predictor.predict(match)
    response = football_analyst.answer_question_match(match_data=match_request, prediction=match_prediction, question=mensaje)
    print("Match Data:", match_request)
    print("Prediction:", match_prediction)
    print("Response:", response)
    
    
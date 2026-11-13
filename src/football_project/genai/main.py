from football_project.genai.football_analyst import FootballAnalyst
from football_project.ml.contracts.contracts import MatchRequest, MatchPrediction
from football_project.repositories.factory import create_match_repository
from football_project.ml.predictors.match_predictor import MatchPredictor

if __name__ == "__main__":
    football_analyst = FootballAnalyst()
    predictor = MatchPredictor(
        model_path="models/model.joblib",
        manifest_path="models/manifest.json"
    )
    match = create_match_repository().get_random_match()
    # football_analyst.analyze_match(
    #     match_data=match,
    #     prediction=predictor.predict_request(
    #         input_data=MatchRequest(**match.to_dict()),
    # )
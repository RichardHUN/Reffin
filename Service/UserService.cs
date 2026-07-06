using Lombok.NET;
using Reffin.Data.Repositories;
using Reffin.Models;

namespace Reffin.Service
{
    public interface IUserService
    {
        Task<UserEntity?> GetUserByIdAsync(Guid userId);
        Task<UserEntity?> GetUserByUsernameAsync(string username);
        Task<IEnumerable<UserEntity>> GetAllUsersAsync();
        Task<UserEntity> CreateUserAsync(User user);
        Task<UserEntity> UpdateUserAsync(User user);
        Task DeleteUserAsync(Guid userId);
        Task<bool> UserExistsAsync(Guid userId);
    }

    public class UserService : IUserService
    {
        private readonly IUserRepository _userRepository;

        public UserService(IUserRepository userRepository)
        {
            _userRepository = userRepository;
        }

        public Task<UserEntity> CreateUserAsync(User user)
        {
            return _userRepository.CreateUserAsync(user);
        }

        public Task DeleteUserAsync(Guid userId)
        {
            return _userRepository.DeleteUserAsync(userId);
        }

        public Task<IEnumerable<UserEntity>> GetAllUsersAsync()
        {
            return _userRepository.GetAllUsersAsync();
        }

        public Task<UserEntity?> GetUserByIdAsync(Guid userId)
        {
            return _userRepository.GetUserByIdAsync(userId);
        }

        public Task<UserEntity?> GetUserByUsernameAsync(string username)
        {
            return _userRepository.GetUserByUsernameAsync(username);
        }

        public Task<UserEntity> UpdateUserAsync(User user)
        {
            return _userRepository.UpdateUserAsync(user);
        }

        public Task<bool> UserExistsAsync(Guid userId)
        {
            return _userRepository.UserExistsAsync(userId);
        }
    }
}
